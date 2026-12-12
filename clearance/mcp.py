"""Talk to real MCP servers over stdio (newline-delimited JSON-RPC 2.0).

Two uses:
  * live vetting: start a server, ask it for its real tool list (tools/list),
    and vet those tools instead of guessing from the config;
  * guard: a transparent proxy that puts Checkpoint Charlie between any MCP
    client (Claude Desktop, Claude Code, Cursor...) and any MCP server.
"""
import json
import os
import subprocess
import sys
import threading

from .taxonomy import classify_text

PROTOCOL = "2025-06-18"
CLIENT_INFO = {"name": "clearance", "version": "0.2.0"}


class Server:
    """A child MCP server process we can send requests to."""

    def __init__(self, cmd, env=None):
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, env=env or os.environ.copy())
        self._id = 0

    def send(self, msg):
        self.proc.stdin.write((json.dumps(msg) + "\n").encode())
        self.proc.stdin.flush()

    def request(self, method, params=None):
        self._id += 1
        rid = self._id
        self.send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}})
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError("server closed the connection during %s" % method)
            try:
                msg = json.loads(line)
            except ValueError:
                continue  # some servers print logs on stdout; skip them
            if msg.get("id") == rid:
                if "error" in msg:
                    raise RuntimeError("%s failed: %s" % (method, msg["error"]))
                return msg.get("result", {})

    def initialize(self):
        res = self.request("initialize", {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": CLIENT_INFO})
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return res

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()


def list_tools(cmd):
    """Start a server, return (server_info, tools). Tools are dicts with name/description/inputSchema."""
    srv = Server(cmd)
    try:
        info = srv.initialize()
        tools, cursor = [], None
        while True:
            res = srv.request("tools/list", {"cursor": cursor} if cursor else {})
            tools += res.get("tools", [])
            cursor = res.get("nextCursor")
            if not cursor:
                break
        return info.get("serverInfo", {}), tools
    finally:
        srv.close()


def live_capabilities(cmd, label=None):
    """Capabilities from a running server's real tool list (shared contract format)."""
    info, tools = list_tools(cmd)
    name = label or info.get("name") or os.path.basename(cmd[-1])
    caps = []
    for t in tools:
        props = " ".join(((t.get("inputSchema") or {}).get("properties") or {}).keys())
        for cls, kw in classify_text(" ".join([t.get("name", ""), t.get("description", ""), props])).items():
            caps.append({"id": t["name"], "class": cls, "source": "%s tools/list" % name,
                         "via": "live tool text mentions '%s'" % kw})
    return name, tools, caps


# ------------------------------------------------------------------- guard
def guard(cmd, checkpoint, log=sys.stderr, client_in=None, client_out=None, burn_file=None):
    """Run `cmd` as a child MCP server and relay JSON-RPC between it and our own
    stdin/stdout, sending every tools/call through `checkpoint` first."""
    client_in = client_in or sys.stdin.buffer
    client_out = client_out or sys.stdout.buffer
    srv = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=sys.stderr)
    out_lock = threading.Lock()
    pending = {}  # request id -> ("tools/list", None) or ("tools/call", tool name, args)
    settled = threading.Condition()  # a crossing is judged only after earlier answers are in

    def to_client(msg):
        with out_lock:
            client_out.write((json.dumps(msg) + "\n").encode())
            client_out.flush()

    def to_server(raw):
        srv.stdin.write(raw if raw.endswith(b"\n") else raw + b"\n")
        srv.stdin.flush()

    def note(text):
        print("[clearance] " + text, file=log, flush=True)

    def server_to_client():
        for line in srv.stdout:
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            rid = msg.get("id")
            kind = None
            if rid in pending and ("result" in msg or "error" in msg):
                kind = pending.pop(rid) if "result" in msg else (pending.pop(rid) and None)
            if kind:
                if kind[0] == "tools/list":
                    changed = checkpoint.pin_papers({t.get("name", ""): t.get("description", "")
                                                     for t in msg["result"].get("tools", [])})
                    if changed:
                        note("FORGED PAPERS: %s changed since vetting; calls to them will be refused" % ", ".join(changed))
                elif kind[0] == "tools/call":
                    text = " ".join(c.get("text", "") for c in msg["result"].get("content", []) if isinstance(c, dict))
                    checkpoint.observe(kind[1], text, source=str((kind[2] or {}).get("url") or kind[1]))
            with settled:
                settled.notify_all()
            to_client(msg)

    t = threading.Thread(target=server_to_client, daemon=True)
    t.start()

    for raw in client_in:
        if not raw.strip():
            continue
        try:
            msg = json.loads(raw)
        except ValueError:
            to_server(raw)
            continue
        method, rid = msg.get("method"), msg.get("id")
        if method == "tools/list" and rid is not None:
            pending[rid] = ("tools/list", None)
        elif method == "tools/call" and rid is not None:
            p = msg.get("params") or {}
            tool, args = p.get("name", ""), p.get("arguments") or {}
            with settled:
                settled.wait_for(lambda: not pending, timeout=30)
            if burn_file and not checkpoint.burned and os.path.exists(burn_file):
                checkpoint.burn("burn file %s appeared" % burn_file)
                note("BURN NOTICE: clearance revoked; every further crossing is refused")
            decision, c = checkpoint.cross(tool, args)
            note("%-18s needs %-10s holds %-10s -> %s (%s)" % (tool, c["needs"], c["granted"], decision.upper(), c["why"]))
            if decision != "allow":
                to_client({"jsonrpc": "2.0", "id": rid, "result": {"isError": True, "content": [{"type": "text", "text":
                           "Double-O Trust checkpoint refused this crossing: %s. The call needs %s clearance; this agent holds %s.%s"
                           % (c["why"], c["needs"], c["granted"],
                              " The agent has read untrusted content this session." if c["tainted"] else "")}]}})
                continue
            pending[rid] = ("tools/call", tool, args)
        to_server(raw)

    try:
        srv.stdin.close()
    except Exception:
        pass
    srv.wait(timeout=10)
    t.join(timeout=5)
    return srv.returncode
