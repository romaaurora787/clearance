"""Scanner: read an agent's set-up and list its capabilities (workstream B1).

Reads, from a file or a whole folder (one folder = one agent):
  * MCP configs: .mcp.json, claude_desktop_config.json, VS Code mcp.json
    ({"mcpServers": {...}} or {"servers": {...}})
  * tool definitions: OpenAI function lists, Anthropic tool lists, MCP tools/list
    results ({"tools": [...]})
  * Python agent code (LangChain @tool functions, shell/HTTP/email calls)
  * requirements.txt / pyproject.toml (packages that give an agent code execution)

Output: a list of capability dicts and a list of raw findings, in the shared
contract format (see README "Shared contract").
"""
import json
import os
import re

from .taxonomy import (LITERAL_SECRET_RE, SECRET_KEY_RE, classify_server,
                       classify_text)

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}
MAX_BYTES = 2_000_000


def _line_of(text, needle, start=0):
    i = text.find(needle, start)
    return text.count("\n", 0, i) + 1 if i >= 0 else 1


def _read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _cap(cap_id, cls, source, via):
    return {"id": cap_id, "class": cls, "source": source, "via": via}


# ---------------------------------------------------------------- JSON files
def _scan_mcp_servers(servers, text, rel, caps, raw):
    for name, spec in servers.items():
        if not isinstance(spec, dict):
            continue
        cmd = str(spec.get("command", ""))
        args = [str(a) for a in spec.get("args", []) or []]
        url = str(spec.get("url", ""))
        blob = " ".join([name, cmd, url] + args)
        src = "%s:%d" % (rel, _line_of(text, '"%s"' % name))

        needle, classes = classify_server(blob)
        if needle:
            for cls in classes:
                caps.append(_cap(name, cls, src, "known server '%s'" % needle))
        else:
            for cls, kw in classify_text(name + " " + " ".join(args)).items():
                caps.append(_cap(name, cls, src, "name/args mention '%s'" % kw))
        if url and not needle:
            caps.append(_cap(name, "SEND_OUT", src, "remote server at %s" % url))

        # Filesystem scope: the whole disk or home folder is not need-to-know.
        if "filesystem" in blob.lower():
            for a in args:
                if a in ("/", "~", "~/", "/Users", "/home", "C:\\", "C:/"):
                    raw.append({"rule": "BROAD_FILESYSTEM", "severity": "medium",
                                "why": "Server '%s' can see '%s', far more than any one task needs." % (name, a),
                                "fix": "Point it at the one project folder the agent actually works in.",
                                "evidence": src})

        # Supply chain: npx -y <package> with no version pinned.
        if cmd.endswith("npx") or cmd == "npx" or "uvx" in cmd:
            pkgs = [a for a in args if not a.startswith("-")]
            if pkgs:
                pkg = pkgs[0]
                pinned = re.search(r".@[\w.\-]+$", pkg) or "==" in pkg
                if not pinned:
                    raw.append({"rule": "UNPINNED_SERVER", "severity": "low",
                                "why": "'%s' runs whatever version of '%s' is newest at start-up; a hijacked release would run with this agent's powers." % (name, pkg),
                                "fix": "Pin an exact version (e.g. %s@1.2.3) and review updates." % pkg,
                                "evidence": src})

        # Secrets handed to the server.
        for key, val in (spec.get("env") or {}).items():
            if SECRET_KEY_RE.search(key):
                ksrc = "%s:%d" % (rel, _line_of(text, '"%s"' % key))
                caps.append(_cap("secret:" + key, "READ_PRIVATE", ksrc, "secret passed to '%s'" % name))
                v = str(val)
                if v and not v.startswith(("${", "$", "<", "{{")) and (LITERAL_SECRET_RE.search(v) or len(v) >= 20):
                    raw.append({"rule": "SECRET_IN_CONFIG", "severity": "high",
                                "why": "The value of %s is written in plain text in the config file. Anyone (or any agent) who can read the file has it." % key,
                                "fix": "Move it to the OS keychain or an environment variable, and rotate it now.",
                                "evidence": ksrc})


def _scan_tool_list(tools, text, rel, caps):
    for t in tools:
        if not isinstance(t, dict):
            continue
        fn = t.get("function", t)  # OpenAI wraps in {"type":"function","function":{...}}
        name = str(fn.get("name", ""))
        if not name:
            continue
        desc = str(fn.get("description", ""))
        params = fn.get("parameters") or fn.get("input_schema") or fn.get("inputSchema") or {}
        pnames = " ".join((params.get("properties") or {}).keys()) if isinstance(params, dict) else ""
        src = "%s:%d" % (rel, _line_of(text, '"%s"' % name))
        for cls, kw in classify_text(" ".join([name, desc, pnames])).items():
            caps.append(_cap(name, cls, src, "tool text mentions '%s'" % kw))


def _scan_json(path, rel, caps, raw):
    text = _read(path)
    try:
        data = json.loads(text)
    except ValueError:
        return False
    if isinstance(data, dict) and isinstance(data.get("mcpServers") or data.get("servers"), dict):
        _scan_mcp_servers(data.get("mcpServers") or data.get("servers"), text, rel, caps, raw)
        return True
    if isinstance(data, dict) and isinstance(data.get("tools"), list):
        _scan_tool_list(data["tools"], text, rel, caps)
        return True
    if isinstance(data, list) and data and isinstance(data[0], dict) and ("function" in data[0] or "name" in data[0]):
        _scan_tool_list(data, text, rel, caps)
        return True
    return False


# -------------------------------------------------------------- Python files
PY_SIGNALS = [
    ("EXEC", r"\b(ShellTool|BashProcess|PythonREPLTool|PythonAstREPLTool|subprocess\.(run|Popen|call|check_output)|os\.system|os\.popen)\b"),
    ("READ_UNTRUSTED", r"\b(requests\.get|httpx\.get|urlopen|WebBaseLoader|TavilySearch\w*|DuckDuckGoSearch\w*|SerpAPI\w*|BeautifulSoup|imaplib)\b"),
    ("SEND_OUT", r"\b(requests\.post|httpx\.post|smtplib|SendGrid\w*|slack_sdk|WebClient\(|send_message|sendmail)\b"),
    ("WRITE", r"(open\([^)\n]*['\"][wa]b?['\"]|\.write_text\(|shutil\.rmtree|os\.remove|os\.unlink)"),
    ("READ_PRIVATE", r"\b(os\.environ|os\.getenv|load_dotenv|sqlite3\.connect|psycopg2?\.connect)\b"),
    ("MONEY", r"\b(stripe\.|PaymentIntent|create_payment|transfer_funds)"),
]
TOOL_DEF_RE = re.compile(r"@tool[^\n]*\n\s*(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)[^\n]*\n((?:\s*(?:\"\"\"|''')[\s\S]*?(?:\"\"\"|'''))?)")


def _scan_python(path, rel, caps, raw):
    text = _read(path)
    for cls, pat in PY_SIGNALS:
        for m in re.finditer(pat, text):
            caps.append(_cap(m.group(0).split("(")[0], cls, "%s:%d" % (rel, _line_of(text, m.group(0), m.start())), "code calls %s" % m.group(0).split("(")[0]))
    for m in TOOL_DEF_RE.finditer(text):
        name, params, doc = m.group(1), m.group(2), m.group(3)
        src = "%s:%d" % (rel, text.count("\n", 0, m.start()) + 2)
        for cls, kw in classify_text(" ".join([name, params, doc])).items():
            caps.append(_cap(name, cls, src, "@tool '%s' mentions '%s'" % (name, kw)))
    for m in LITERAL_SECRET_RE.finditer(text):
        raw.append({"rule": "SECRET_IN_CODE", "severity": "high",
                    "why": "A credential (%s…) is written into the agent's code." % m.group(0)[:6],
                    "fix": "Remove it, rotate it, and load it from the environment or a vault.",
                    "evidence": "%s:%d" % (rel, _line_of(text, m.group(0)))})
    return True


# --------------------------------------------------------- dependency files
RISKY_PACKAGES = {
    "langchain-experimental": ("EXEC", "ships Python REPL tools"),
    "langchain_experimental": ("EXEC", "ships Python REPL tools"),
    "open-interpreter": ("EXEC", "runs code on the host"),
    "e2b": ("EXEC", "runs code (sandboxed)"),
    "browser-use": ("READ_UNTRUSTED", "drives a web browser"),
    "playwright": ("READ_UNTRUSTED", "drives a web browser"),
    "selenium": ("READ_UNTRUSTED", "drives a web browser"),
}


def _scan_deps(path, rel, caps):
    text = _read(path)
    low = text.lower()
    for pkg, (cls, why) in RISKY_PACKAGES.items():
        if re.search(r"(^|[\s\"'])" + re.escape(pkg) + r"\b", low, re.M):
            caps.append(_cap(pkg, cls, "%s:%d" % (rel, _line_of(low, pkg)), "dependency %s %s" % (pkg, why)))
    return True


# ------------------------------------------------------------------ driver
def scan(path):
    """Scan a file or folder. Returns (capabilities, raw_findings, files_read)."""
    caps, raw, files = [], [], []
    root = path if os.path.isdir(path) else os.path.dirname(path) or "."
    targets = []
    if os.path.isdir(path):
        for d, dirs, fs in os.walk(path):
            dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
            targets += [os.path.join(d, f) for f in sorted(fs)]
    else:
        targets = [path]
    for p in targets:
        if os.path.getsize(p) > MAX_BYTES:
            continue
        rel = os.path.relpath(p, root)
        name = os.path.basename(p).lower()
        used = False
        if name.endswith(".json"):
            used = _scan_json(p, rel, caps, raw)
        elif name.endswith(".py"):
            used = _scan_python(p, rel, caps, raw)
        elif name.startswith("requirements") and name.endswith(".txt") or name == "pyproject.toml":
            used = _scan_deps(p, rel, caps)
        if used:
            files.append(rel)
    return caps, raw, files
