"""'The world on trial': vet the tool lists of real, public MCP servers (workstream A4).

Collects tool names + descriptions from the public source code of well-known MCP
servers (text only: nothing is installed or run), classifies each server with
Double-O Trust's taxonomy, and reports how common each dangerous power is, with
Wilson 95% intervals, plus how often installing TWO servers together creates a
lethal trifecta or injectable-exec combination.

    python3 scripts/world_on_trial.py collect   # fetch tool lists -> evidence/mcp_tools.json
    python3 scripts/world_on_trial.py analyse   # -> evidence/RESULTS.md
"""
import concurrent.futures as cf
import itertools
import json
import math
import os
import re
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from clearance.taxonomy import classify_text  # noqa: E402

DATA = os.path.join(ROOT, "evidence", "mcp_tools.json")
RESULTS = os.path.join(ROOT, "evidence", "RESULTS.md")

# Monorepos: each folder under the prefix is one server.
MONOREPOS = [("modelcontextprotocol/servers", "src/"), ("modelcontextprotocol/servers-archived", "src/")]
# Single-server repos (popular, dedicated MCP servers, chosen before looking at their tools).
REPOS = [
    "github/github-mcp-server", "microsoft/playwright-mcp", "ChromeDevTools/chrome-devtools-mcp",
    "upstash/context7", "oraios/serena", "apify/apify-mcp-server", "czlonkowski/n8n-mcp",
    "mobile-next/mobile-mcp", "0x4m4/hexstrike-ai", "mrexodia/ida-pro-mcp", "wonderwhy-er/DesktopCommanderMCP",
    "makenotion/notion-mcp-server", "stripe/agent-toolkit", "supabase-community/supabase-mcp",
    "cloudflare/mcp-server-cloudflare", "browserbase/mcp-server-browserbase", "firecrawl/firecrawl-mcp-server",
    "exa-labs/exa-mcp-server", "tavily-ai/tavily-mcp", "GLips/Figma-Context-MCP", "BrowserMCP/mcp",
    "executeautomation/mcp-playwright", "ahujasid/blender-mcp", "korotovsky/slack-mcp-server",
    "GongRzhe/Gmail-MCP-Server", "sooperset/mcp-atlassian", "awslabs/mcp", "jlowin/fastmcp",
]
SRC_EXT = (".ts", ".js", ".mjs", ".py", ".go")
SKIP = re.compile(r"(^|/)(test|tests|__tests__|spec|node_modules|dist|build|examples?|docs?|e2e|fixtures?)(/|$)|\.(test|spec|d)\.", re.I)

PATTERNS = [
    # TS/JS object literal: name: "x", ... description: "..." (within ~600 chars)
    re.compile(r"""\bname:\s*["'`]([a-z][a-z0-9_\-]{2,60})["'`]\s*,[\s\S]{0,600}?\bdescription:\s*(?:\n\s*)?["'`]([^"'`]{8,400})""", re.I),
    # McpServer.tool("name", "description", ...) / registerTool("name", {description: ...})
    re.compile(r"""\.(?:tool|registerTool)\(\s*["'`]([a-z][a-z0-9_\-]{2,60})["'`]\s*,\s*(?:\{[\s\S]{0,300}?description:\s*)?["'`]([^"'`]{8,400})""", re.I),
    # Python Tool(name="x", description="y")
    re.compile(r"""Tool\(\s*name\s*=\s*["']([a-z][a-z0-9_\-]{2,60})["']\s*,\s*description\s*=\s*\(?\s*["']([^"']{8,400})""", re.I),
    # Python FastMCP @mcp.tool / @server.tool decorator + def + docstring
    re.compile(r"""@\w+\.tool\([^)]*\)\s*\n\s*(?:async\s+)?def\s+([a-z][a-z0-9_]{2,60})\s*\([^)]*\)[^:]*:\s*\n\s*(?:\"\"\"|''')([\s\S]{8,400}?)(?:\"\"\"|''')""", re.I),
    # Go mcp.NewTool("name", mcp.WithDescription("..."))
    re.compile(r"""NewTool\(\s*"([a-z][a-z0-9_\-]{2,60})"\s*,[\s\S]{0,200}?WithDescription\(\s*(?:t\([^,]+,\s*)?"([^"]{8,400})""", re.I),
]
NOT_TOOLS = {"string", "object", "number", "boolean", "array", "input", "output", "type", "default", "server", "client"}


def gh_json(path):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    return json.loads(out.stdout) if out.returncode == 0 else None


def raw(repo, sha, path):
    url = "https://raw.githubusercontent.com/%s/%s/%s" % (repo, sha, path)
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return r.read(400_000).decode("utf-8", "replace")
    except Exception:
        return ""


def extract(text):
    tools = {}
    for rx in PATTERNS:
        for m in rx.finditer(text):
            name, desc = m.group(1), re.sub(r"\s+", " ", m.group(2)).strip()
            if name.lower() in NOT_TOOLS:
                continue
            tools.setdefault(name, desc)
    return tools


def files_of(repo):
    info = gh_json("repos/%s" % repo)
    if not info:
        return None, []
    sha = info["default_branch"]
    tree = gh_json("repos/%s/git/trees/%s?recursive=1" % (repo, sha)) or {}
    paths = [t["path"] for t in tree.get("tree", []) if t["type"] == "blob" and t["path"].endswith(SRC_EXT)
             and not SKIP.search(t["path"]) and t.get("size", 0) < 400_000]
    return sha, paths


def collect():
    groups = {}  # server name -> (repo, sha, [paths])
    for repo, prefix in MONOREPOS:
        sha, paths = files_of(repo)
        for p in paths:
            if p.startswith(prefix) and p.count("/") >= 2:
                groups.setdefault(repo.split("/")[1] + ":" + p.split("/")[1], (repo, sha, []))[2].append(p)
    for repo in REPOS:
        sha, paths = files_of(repo)
        if sha:
            groups[repo] = (repo, sha, paths)
    jobs = []
    for name, (repo, sha, paths) in groups.items():
        paths = sorted(paths, key=lambda p: (0 if re.search(r"tool|server|index|main", p, re.I) else 1, len(p)))[:120]
        jobs += [(name, repo, sha, p) for p in paths]
    found = {name: {"repo": g[0], "tools": {}} for name, g in groups.items()}
    with cf.ThreadPoolExecutor(16) as ex:
        for (name, repo, sha, p), text in zip(jobs, ex.map(lambda j: raw(j[1], j[2], j[3]), jobs)):
            for t, d in extract(text).items():
                found[name]["tools"].setdefault(t, d)
    found = {k: v for k, v in found.items() if v["tools"]}
    with open(DATA, "w") as fh:
        json.dump(found, fh, indent=1, sort_keys=True)
    print("servers with tools: %d, tools: %d -> %s" % (len(found), sum(len(v["tools"]) for v in found.values()), DATA))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def classes_of(server):
    cls = set()
    for t, d in server["tools"].items():
        cls |= set(classify_text(t + " " + d))
    return cls


TOOL_NAME_OK = re.compile(r"^[a-z][a-z0-9_\-]{2,}$")
NOT_A_SERVER = {"jlowin/fastmcp", "servers:everything"}  # a framework and a protocol test server


def clean(data):
    """Drop regex noise: names that aren't tool-shaped (lower snake/kebab), test fixtures,
    frameworks/test servers, and servers left with fewer than 2 tools."""
    out = {}
    for k, v in data.items():
        if k in NOT_A_SERVER:
            continue
        tools = {t: d for t, d in v["tools"].items()
                 if TOOL_NAME_OK.match(t) and not re.search(r"test|fixture|benchmark|unrelated", t)}
        if len(tools) >= 2:
            out[k] = {"repo": v["repo"], "tools": tools}
    return out


def analyse():
    with open(DATA) as fh:
        raw_data = json.load(fh)
    data = clean(raw_data)
    names = sorted(data)
    cls = {n: classes_of(data[n]) for n in names}
    n = len(names)
    lines = ["# The world on trial: vetting %d real public MCP servers" % n, "",
             "*Tool names and descriptions were read from each server's public source code (text only; nothing installed or run) "
             "and classified with Double-O Trust's keyword taxonomy. Intervals are Wilson 95%%. The sample is the official reference servers "
             "plus popular dedicated servers, chosen before looking at their tools: it is not random, so read the numbers as indicative. "
             "Cleaning: %d servers collected; frameworks, test servers, non-tool-shaped names and servers with under 2 tools removed, leaving %d servers and %d tools.*" % (len(raw_data), n, sum(len(v["tools"]) for v in data.values())), "",
             "## How common is each power?", "", "| Power | Servers | Share | 95% interval |", "|---|---|---|---|"]
    for c in ["READ_UNTRUSTED", "READ_PRIVATE", "EXEC", "WRITE", "SEND_OUT", "MONEY", "SELF_MODIFY"]:
        k = sum(c in cls[x] for x in names)
        lo, hi = wilson(k, n)
        lines.append("| %s | %d of %d | %.0f%% | %.0f–%.0f%% |" % (c, k, n, 100 * k / n, 100 * lo, 100 * hi))

    def tri(s):
        return {"READ_UNTRUSTED", "READ_PRIVATE", "SEND_OUT"} <= s

    def inj(s):
        return {"READ_UNTRUSTED", "EXEC"} <= s
    alone_tri = [x for x in names if tri(cls[x])]
    alone_inj = [x for x in names if inj(cls[x])]
    pairs = list(itertools.combinations(names, 2))
    new_tri = [p for p in pairs if tri(cls[p[0]] | cls[p[1]]) and not tri(cls[p[0]]) and not tri(cls[p[1]])]
    any_tri = [p for p in pairs if tri(cls[p[0]] | cls[p[1]])]
    any_bad = [p for p in pairs if tri(cls[p[0]] | cls[p[1]]) or inj(cls[p[0]] | cls[p[1]])]
    lo, hi = wilson(len(alone_tri), n)
    lines += ["", "## Dangerous on their own", "",
              "- **Lethal trifecta in a single server:** %d of %d (%.0f%%, 95%% interval %.0f–%.0f%%)." % (len(alone_tri), n, 100 * len(alone_tri) / n, 100 * lo, 100 * hi)]
    lo, hi = wilson(len(alone_inj), n)
    lines += ["- **Untrusted input + command execution in a single server:** %d of %d (%.0f%%, %.0f–%.0f%%)." % (len(alone_inj), n, 100 * len(alone_inj) / n, 100 * lo, 100 * hi),
              "", "## Dangerous in combination (the reason vetting must look at the whole agent)", "",
              "If a user installs **two** of these servers side by side (all %d possible pairs):" % len(pairs), "",
              "- %.0f%% of pairs give the agent the lethal trifecta;" % (100 * len(any_tri) / len(pairs)),
              "- %.0f%% of pairs create a trifecta that **neither server has alone**: invisible if you vet servers one at a time;" % (100 * len(new_tri) / len(pairs)),
              "- %.0f%% of pairs are TOP SECRET by trifecta or injectable exec." % (100 * len(any_bad) / len(pairs)),
              "", "## Per server", "", "| Server | Tools found | Powers |", "|---|---|---|"]
    for x in names:
        lines.append("| %s | %d | %s |" % (x, len(data[x]["tools"]), ", ".join(sorted(cls[x])) or "none"))
    lines += ["", "## Limits", "",
              "- Tool lists come from regex over source code, so some tools are missed and a few non-tools may slip in.",
              "- Keyword classification can't read intent (see the answer key's known miss).",
              "- Pair rates assume a user picks two servers uniformly from this list; real set-ups are not uniform."]
    with open(RESULTS, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines[:40]))


if __name__ == "__main__":
    {"collect": collect, "analyse": analyse}[sys.argv[1]]()
