"""A randomly sampled study: servers drawn at random (fixed seed) from the public MCP Registry,
tool lists read from their public source code, then vetted with the same rules as the Control Room.

    python3 scripts/random_study.py sample   # draw the sample from evidence/random_study/registry.json
    python3 scripts/random_study.py collect  # read tools from each sampled repo (public GitHub, read-only)
    python3 scripts/random_study.py analyse  # vet and write RESULTS.md + dataset

Passive and read-only: public registry listing and public source files only.
"""
import concurrent.futures as cf
import json
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from world_on_trial import extract as _extract, gh_json, raw, SKIP, wilson  # noqa: E402

SRC_EXT = (".ts", ".tsx", ".js", ".mjs", ".cjs", ".py", ".go", ".rs", ".java", ".kt", ".cs", ".rb", ".php")
EXTRA = [
    # quoted keys: {"name": "x", "description": "..."}
    re.compile(r"""["']name["']\s*:\s*["']([a-z][a-z0-9_\-]{2,60})["']\s*,[\s\S]{0,400}?["']description["']\s*:\s*["']([^"']{8,400})""", re.I),
    # Python decorator with explicit name/description
    re.compile(r"""\.tool\(\s*name\s*=\s*["']([a-z][a-z0-9_\-]{2,60})["']\s*,\s*description\s*=\s*["']([^"']{8,400})""", re.I),
    # Rust rmcp: #[tool(description = "...")] ... fn name
    re.compile(r"""#\[tool\([^\]]*?description\s*=\s*"([^"]{8,400})"[^\]]*\]\s*(?:pub\s+)?(?:async\s+)?fn\s+([a-z][a-z0-9_]{2,60})""", re.I),
    # Java Spring AI / MCP: @Tool(description = "...") ... method
    re.compile(r"""@Tool\([^)]*?description\s*=\s*"([^"]{8,400})"[^)]*\)\s*(?:public\s+)?[\w<>\[\], ]+\s+([a-z][A-Za-z0-9_]{2,60})\s*\(""", re.I),
    # C#: [McpServerTool ...] [Description("...")] ... Name(
    re.compile(r"""\[McpServerTool[^\]]*\][\s\S]{0,200}?Description\("([^"]{8,400})"\)\][\s\S]{0,200}?\s([A-Z][A-Za-z0-9_]{2,60})\s*\(""", re.I),
]
REVERSED = {2, 3, 4}  # these patterns capture (description, name)


def extract(text):
    tools = _extract(text)
    for i, rx in enumerate(EXTRA):
        for m in rx.finditer(text):
            name, desc = (m.group(2), m.group(1)) if i in REVERSED else (m.group(1), m.group(2))
            name = re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower() if i == 4 else name
            tools.setdefault(name, re.sub(r"\s+", " ", desc).strip())
    return tools

D = os.path.join(ROOT, "evidence", "random_study")
SEED, N = 20261212, 80


def repo_of(url):
    m = re.match(r"https?://github\.com/([^/\s]+)/([^/\s#?]+)", url or "")
    return "%s/%s" % (m.group(1), m.group(2).removesuffix(".git")) if m else None


def sample():
    path = os.path.join(D, "registry.json")
    if os.path.exists(path):
        reg = json.load(open(path))
    else:  # the repo keeps the frame compressed
        import gzip
        reg = json.load(gzip.open(path + ".gz", "rt"))
    by_repo = {}
    for name, s in sorted(reg.items()):
        r = repo_of(s["repo"])
        if r:
            by_repo.setdefault((r.lower(), s.get("subfolder", "")), s)  # one entry per repo+folder
    frame = sorted(by_repo)
    rng = random.Random(SEED)
    picked = rng.sample(frame, min(N, len(frame)))
    out = [{"server": by_repo[k]["name"], "repo": repo_of(by_repo[k]["repo"]), "subfolder": k[1]} for k in picked]
    json.dump({"seed": SEED, "frame_size": len(frame), "registry_size": len(reg), "sample": out},
              open(os.path.join(D, "sample.json"), "w"), indent=1)
    print("frame %d (from %d registry entries), sampled %d" % (len(frame), len(reg), len(out)))


def collect_one(item):
    repo, sub = item["repo"], (item.get("subfolder") or "").strip("/")
    info = gh_json("repos/%s" % repo)
    if not info:
        return dict(item, status="repo unavailable (deleted or private)", tools={}, files_read=0)
    sha = info["default_branch"]
    tree = gh_json("repos/%s/git/trees/%s?recursive=1" % (repo, sha)) or {}
    paths = [t["path"] for t in tree.get("tree", []) if t["type"] == "blob" and t["path"].endswith(SRC_EXT)
             and not SKIP.search(t["path"]) and t.get("size", 0) < 400_000 and (not sub or t["path"].startswith(sub + "/"))]
    paths = sorted(paths, key=lambda p: (0 if re.search(r"tool|server|index|main|handler|mcp", p, re.I) else 1, len(p)))[:60]
    tools = {}
    for p in paths:
        for t, d in extract(raw(repo, sha, p)).items():
            tools.setdefault(t, d)
    status = "ok" if tools else ("no source code in repo (wrapper or remote-only)" if not paths else "no tools found in source")
    return dict(item, status=status, tools=tools, files_read=len(paths))


def collect():
    s = json.load(open(os.path.join(D, "sample.json")))
    with cf.ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(collect_one, s["sample"]))
    json.dump(rows, open(os.path.join(D, "dataset.json"), "w"), indent=1, sort_keys=True)
    print("collected %d; with tools %d" % (len(rows), sum(bool(r["tools"]) for r in rows)))


def analyse():
    import itertools
    from world_on_trial import classes_of, TOOL_NAME_OK
    meta = json.load(open(os.path.join(D, "sample.json")))
    rows = json.load(open(os.path.join(D, "dataset.json")))
    for r in rows:
        r["tools"] = {t: d for t, d in r["tools"].items() if TOOL_NAME_OK.match(t) and not re.search(r"test|fixture|benchmark", t)}
        r["powers"] = sorted(classes_of(r))
        if r["status"] == "ok":
            r["status"] = "tools found" if r["tools"] else "only non-tool names found"
    usable = [r for r in rows if len(r["tools"]) >= 1]
    n, N0 = len(usable), len(rows)
    tri = lambda s: {"READ_UNTRUSTED", "READ_PRIVATE", "SEND_OUT"} <= set(s)
    inj = lambda s: {"READ_UNTRUSTED", "EXEC"} <= set(s)
    L = ["# Random-sample study: %d MCP servers drawn from the public MCP Registry" % N0, "",
         "*Sampling frame: every server in the official MCP Registry (registry.modelcontextprotocol.io) with a public GitHub "
         "repository, one entry per repository and folder: **%d** of %d registry entries. **%d** drawn uniformly at random "
         "with seed %d (Python `random.Random(seed).sample`), before looking at any tools. Tool names and descriptions were read "
         "from public source code (up to 60 source files per repo; nothing installed, run or contacted) and classified with Double-O Trust's keyword "
         "taxonomy. Intervals are Wilson 95%%. Pulled on 12 Dec 2026.*" % (meta["frame_size"], meta["registry_size"], N0, meta["seed"]), "",
         "## Coverage", "",
         "- Tools found in source for **%d of %d** sampled servers (%.0f%%). Results below are for these %d." % (n, N0, 100.0 * n / N0, n),
         ] + ["- %s: %d" % (k, v) for k, v in sorted(__import__("collections").Counter(r["status"] for r in rows).items())] + [
         "- Low coverage is itself a finding: many registry entries are thin wrappers around a remote service, so their tools "
         "can't be vetted from code at all. Vetting them needs the live tool list (`clearance vet --live`).", "",
         "## How common is each power?", "", "| Power | Servers | Share | 95% interval |", "|---|---|---|---|"]
    for c in ["READ_UNTRUSTED", "READ_PRIVATE", "EXEC", "WRITE", "SEND_OUT", "MONEY", "SELF_MODIFY"]:
        k = sum(c in r["powers"] for r in usable)
        lo, hi = wilson(k, n)
        L.append("| %s | %d of %d | %.0f%% | %.0f–%.0f%% |" % (c, k, n, 100.0 * k / n, 100 * lo, 100 * hi))
    a_tri = sum(tri(r["powers"]) for r in usable)
    a_inj = sum(inj(r["powers"]) for r in usable)
    pairs = list(itertools.combinations(usable, 2))
    new_tri = sum(tri(set(a["powers"]) | set(b["powers"])) and not tri(a["powers"]) and not tri(b["powers"]) for a, b in pairs)
    any_tri = sum(tri(set(a["powers"]) | set(b["powers"])) for a, b in pairs)
    lo, hi = wilson(a_tri, n); lo2, hi2 = wilson(a_inj, n)
    L += ["", "## Headline numbers", "",
          "- **Lethal trifecta in one server:** %d of %d (%.0f%%, 95%% interval %.0f–%.0f%%)." % (a_tri, n, 100.0 * a_tri / n, 100 * lo, 100 * hi),
          "- **Untrusted input + command execution in one server:** %d of %d (%.0f%%, %.0f–%.0f%%)." % (a_inj, n, 100.0 * a_inj / n, 100 * lo2, 100 * hi2),
          "- **Pairs of servers** (%d possible): %.1f%% give the agent the lethal trifecta; **%.1f%% create one that neither server has alone**." % (len(pairs), 100.0 * any_tri / max(1, len(pairs)), 100.0 * new_tri / max(1, len(pairs))),
          "", "## Compared with the hand-picked study", "",
          "| | Hand-picked (28 popular servers) | Random sample (%d with tools) |" % n, "|---|---|---|",
          "| Lethal trifecta in one server | 32%% (18–51%%) | %.0f%% (%.0f–%.0f%%) |" % (100.0 * a_tri / n, 100 * lo, 100 * hi),
          "| Pairs giving the trifecta | 58%% | %.0f%% |" % (100.0 * any_tri / max(1, len(pairs))),
          "| Pairs creating one neither has alone | see Control Room | %.0f%% |" % (100.0 * new_tri / max(1, len(pairs))), "",
          "The random sample points the same way but is less extreme: popular servers tend to do more (read the web, read your data, send), "
          "while the long tail of the registry is many narrow single-purpose tools. The intervals overlap, so the hand-picked figures "
          "should be read as an upper end, not the typical case.",
          "", "## Every sampled server", "", "| Server (registry name) | Repo | Status | Tools | Powers |", "|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: r["server"]):
        L.append("| %s | %s | %s | %d | %s |" % (r["server"], r["repo"], r["status"], len(r["tools"]), ", ".join(r.get("powers") or []) or "–"))
    L += ["", "## Limits", "",
          "- Random over the *registry*, not over all MCP servers in use: popular servers are not weighted by installs.",
          "- Tool lists come from regex over source code: some tools are missed, a few non-tools may slip in; servers we couldn't read are reported, not dropped silently.",
          "- Powers come from keywords in names and descriptions (the same rules the product uses), so this inherits its known misses, such as innocent-sounding sync tools.",
          "- Data: `dataset.json` (every sampled server, its tools and descriptions as published), `sample.json` (seed and draw), `registry.json` (the frame).",
          ""]
    open(os.path.join(D, "RESULTS.md"), "w").write("\n".join(L))
    summary = {"frame": meta["frame_size"], "drawn": N0, "with_tools": n, "trifecta_alone": a_tri, "exec_injectable": a_inj,
               "pairs": len(pairs), "pairs_trifecta": any_tri, "pairs_new_trifecta": new_tri, "seed": meta["seed"],
               "power_counts": {c: sum(c in r["powers"] for r in usable) for c in ["READ_UNTRUSTED", "READ_PRIVATE", "EXEC", "WRITE", "SEND_OUT", "MONEY", "SELF_MODIFY"]}}
    json.dump(summary, open(os.path.join(D, "summary.json"), "w"), indent=1)
    print(json.dumps(summary))


if __name__ == "__main__":
    {"sample": sample, "collect": collect, "analyse": analyse}[sys.argv[1]]()
