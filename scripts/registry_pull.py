"""Pull every server listed in the public MCP Registry (registry.modelcontextprotocol.io). Read-only."""
import json, sys, urllib.parse, urllib.request
out, cursor, pages = {}, None, 0
import time; t0 = time.time()
while True:
    q = {"limit": 100, "version": "latest"}
    if cursor:
        q["cursor"] = cursor
    with urllib.request.urlopen("https://registry.modelcontextprotocol.io/v0/servers?" + urllib.parse.urlencode(q), timeout=30) as r:
        d = json.load(r)
    pages += 1
    if pages % 25 == 0: print("page", pages, "entries", len(out), "%.0fs" % (time.time() - t0), flush=True)
    for item in d.get("servers", []):
        s = item.get("server", {})
        repo = (s.get("repository") or {}).get("url", "")
        out[s.get("name")] = {"name": s.get("name"), "description": s.get("description", ""), "repo": repo,
                              "subfolder": (s.get("repository") or {}).get("subfolder", ""),
                              "remote_only": bool(s.get("remotes")) and not s.get("packages")}
    cursor = (d.get("metadata") or {}).get("nextCursor")
    if not cursor or pages > 3000:
        break
json.dump(out, open(sys.argv[1], "w"), indent=0, sort_keys=True)
print("pages", pages, "servers", len(out), "with github repo", sum("github.com" in v["repo"] for v in out.values()))
