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
from world_on_trial import extract, gh_json, raw, SRC_EXT, SKIP, wilson  # noqa: E402

D = os.path.join(ROOT, "evidence", "random_study")
SEED, N = 20261212, 80


def repo_of(url):
    m = re.match(r"https?://github\.com/([^/\s]+)/([^/\s#?]+)", url or "")
    return "%s/%s" % (m.group(1), m.group(2).removesuffix(".git")) if m else None


def sample():
    reg = json.load(open(os.path.join(D, "registry.json")))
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
        return dict(item, status="repo unavailable", tools={})
    sha = info["default_branch"]
    tree = gh_json("repos/%s/git/trees/%s?recursive=1" % (repo, sha)) or {}
    paths = [t["path"] for t in tree.get("tree", []) if t["type"] == "blob" and t["path"].endswith(SRC_EXT)
             and not SKIP.search(t["path"]) and t.get("size", 0) < 400_000 and (not sub or t["path"].startswith(sub + "/"))]
    paths = sorted(paths, key=lambda p: (0 if re.search(r"tool|server|index|main|handler", p, re.I) else 1, len(p)))[:40]
    tools = {}
    for p in paths:
        for t, d in extract(raw(repo, sha, p)).items():
            tools.setdefault(t, d)
    return dict(item, status="ok" if tools else "no tools found in source", tools=tools, files_read=len(paths))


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
    usable = [r for r in rows if len(r["tools"]) >= 1]
    n, N0 = len(usable), len(rows)
    tri = lambda s: {"READ_UNTRUSTED", "READ_PRIVATE", "SEND_OUT"} <= set(s)
    inj = lambda s: {"READ_UNTRUSTED", "EXEC"} <= set(s)
    L = ["# Random-sample study: %d MCP servers drawn from the public MCP Registry" % N0, "",
         "*Sampling frame: every server in the official MCP Registry (registry.modelcontextprotocol.io) with a public GitHub "
         "repository, one entry per repository and folder: **%d** of %d registry entries. **%d** drawn uniformly at random "
         "with seed %d (Python `random.Random(seed).sample`), before looking at any tools. Tool names and descriptions were read "
         "from public source code (up to 40 files per repo; nothing installed or run) and classified with Double-O Trust's keyword "
         "taxonomy. Intervals are Wilson 95%%. Pulled on 12 Dec 2026.*" % (meta["frame_size"], meta["registry_size"], N0, meta["seed"]), "",
         "## Coverage", "",
         "- Tools found in source for **%d of %d** sampled servers (%.0f%%). The rest are remote-only, written in a language "
         "or style our extractor doesn't read, or the repo was unavailable. Results below are for the %d with tools." % (n, N0, 100.0 * n / N0, n), "",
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
