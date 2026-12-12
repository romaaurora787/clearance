"""Checkpoint Charlie for MCP servers reached over HTTP (Streamable HTTP, including SSE replies).

    clearance guard-http --upstream https://mcp.example.com/mcp --granted SECRET
    # then point the MCP client at http://127.0.0.1:9100/mcp instead of the upstream URL

Every JSON-RPC message the client POSTs is read first: tools/call goes through the
checkpoint (a refusal is answered here and never reaches the server), tools/list
replies pin the tools' papers, and tool results are read to learn secrets and taint.
Replies may be plain JSON or a text/event-stream; both are relayed unchanged.
Headers such as Authorization and Mcp-Session-Id pass through. Standard library only.
Binds to 127.0.0.1.
"""
import json
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PASS_HEADERS = ("authorization", "mcp-session-id", "mcp-protocol-version", "accept", "content-type", "last-event-id")


def _refusal(rid, c):
    return {"jsonrpc": "2.0", "id": rid, "result": {"isError": True, "content": [{"type": "text", "text":
            "Double-O Trust checkpoint refused this crossing: %s. The call needs %s clearance; this agent holds %s.%s"
            % (c["why"], c["needs"], c["granted"], " The agent has read untrusted content this session." if c["tainted"] else "")}]}}


def _messages_in(body, content_type):
    """JSON-RPC messages inside a reply that is either JSON or an SSE stream."""
    text = body.decode("utf-8", "replace")
    if "text/event-stream" in (content_type or ""):
        out = []
        for line in text.splitlines():
            if line.startswith("data:"):
                try:
                    out.append(json.loads(line[5:].strip()))
                except ValueError:
                    pass
        return out
    try:
        data = json.loads(text)
    except ValueError:
        return []
    return data if isinstance(data, list) else [data]


def make_handler(upstream, checkpoint, log=sys.stderr):
    def note(text):
        print("[double-o-trust] " + text, file=log, flush=True)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _forward(self, method, body=None):
            req = urllib.request.Request(upstream, data=body, method=method)
            for k, v in self.headers.items():
                if k.lower() in PASS_HEADERS:
                    req.add_header(k, v)
            try:
                resp = urllib.request.urlopen(req, timeout=120)
                status, headers, data = resp.status, resp.headers, resp.read()
            except urllib.error.HTTPError as e:
                status, headers, data = e.code, e.headers, e.read()
            return status, headers, data

        def _reply(self, status, headers, data):
            self.send_response(status)
            for k, v in (headers.items() if headers else []):
                if k.lower() in ("content-type", "mcp-session-id", "mcp-protocol-version"):
                    self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            try:
                msg = json.loads(body or b"null")
            except ValueError:
                return self._reply(*self._forward("POST", body))
            msgs = msg if isinstance(msg, list) else [msg]
            pending, refusals, keep = {}, [], []
            for m in msgs:
                if not isinstance(m, dict):
                    keep.append(m)
                    continue
                method, rid = m.get("method"), m.get("id")
                if method == "tools/call" and rid is not None:
                    p = m.get("params") or {}
                    tool, args = p.get("name", ""), p.get("arguments") or {}
                    decision, c = checkpoint.cross(tool, args)
                    note("%-18s needs %-10s holds %-10s -> %s (%s)" % (tool, c["needs"], c["granted"], decision.upper(), c["why"]))
                    if decision != "allow":
                        refusals.append(_refusal(rid, c))
                        continue
                    pending[rid] = ("tools/call", tool, args)
                elif method == "tools/list" and rid is not None:
                    pending[rid] = ("tools/list", None, None)
                keep.append(m)
            if not keep:  # everything in this POST was refused
                data = json.dumps(refusals if isinstance(msg, list) else refusals[0]).encode()
                return self._reply(200, {"Content-Type": "application/json"}, data)
            out = json.dumps(keep if isinstance(msg, list) else keep[0]).encode()
            status, headers, data = self._forward("POST", out)
            for r in _messages_in(data, headers.get("Content-Type") if headers else ""):
                kind = pending.get(r.get("id")) if isinstance(r, dict) else None
                if not kind or "result" not in r:
                    continue
                if kind[0] == "tools/list":
                    changed = checkpoint.pin_papers({t.get("name", ""): t.get("description", "") for t in r["result"].get("tools", [])})
                    if changed:
                        note("FORGED PAPERS: %s changed since vetting; calls to them will be refused" % ", ".join(changed))
                else:
                    text = " ".join(c.get("text", "") for c in r["result"].get("content", []) if isinstance(c, dict))
                    checkpoint.observe(kind[1], text, source=str((kind[2] or {}).get("url") or kind[1]))
            if refusals and isinstance(msg, list):  # mixed batch: add our refusals to the server's replies
                try:
                    merged = json.loads(data) + refusals
                    data = json.dumps(merged).encode()
                except (ValueError, TypeError):
                    pass
            self._reply(status, headers, data)

        def do_GET(self):
            self._reply(*self._forward("GET"))

        def do_DELETE(self):
            self._reply(*self._forward("DELETE"))

    return Handler


def serve(upstream, checkpoint, host="127.0.0.1", port=9100):
    httpd = ThreadingHTTPServer((host, port), make_handler(upstream, checkpoint))
    print("Double-O Trust HTTP checkpoint: http://%s:%d/mcp -> %s" % (host, httpd.server_port, upstream), file=sys.stderr)
    return httpd
