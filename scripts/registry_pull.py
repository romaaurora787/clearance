"""Pull every server (latest version) in the public MCP Registry (registry.modelcontextprotocol.io). Read-only.
The listing is sorted by name and the cursor can start anywhere, so we fetch alphabet slices in parallel
and stop each slice where the next one starts. The union is the whole registry."""
import concurrent.futures as cf, json, string, sys, time, urllib.parse, urllib.request

API = "https://registry.modelcontextprotocol.io/v0/servers?"
chars = "-." + string.digits + string.ascii_lowercase
BOUNDS = [""] + [c for c in string.ascii_lowercase[1:]]
# finer slices for the crowded namespaces
for pre in ["ai.", "app.", "com.", "dev.", "io.", "io.github.", "net.", "org."]:
    BOUNDS += [pre] + [pre + c for c in string.ascii_lowercase[1:]]
BOUNDS = sorted(set(BOUNDS))


def get(cursor):
    q = {"limit": 100, "version": "latest"}
    if cursor:
        q["cursor"] = cursor
    for attempt in range(4):
        try:
            with urllib.request.urlopen(API + urllib.parse.urlencode(q), timeout=40) as r:
                return json.load(r)
        except Exception:
            time.sleep(1 + attempt)
    raise RuntimeError("failed at cursor %r" % cursor)


def slice_(i):
    lo, hi = BOUNDS[i], (BOUNDS[i + 1] if i + 1 < len(BOUNDS) else None)
    out, cursor = {}, lo or None
    while True:
        d = get(cursor)
        for item in d.get("servers", []):
            s = item.get("server", {})
            name = s.get("name") or ""
            if hi is not None and name >= hi:
                return out
            if name < lo:
                continue
            rep = s.get("repository") or {}
            out[name] = {"name": name, "description": s.get("description", ""), "repo": rep.get("url", ""),
                         "subfolder": rep.get("subfolder", ""), "remote_only": bool(s.get("remotes")) and not s.get("packages")}
        cursor = (d.get("metadata") or {}).get("nextCursor")
        if not cursor:
            return out


t0 = time.time()
allv = {}
with cf.ThreadPoolExecutor(24) as ex:
    for part in ex.map(slice_, range(len(BOUNDS))):
        allv.update(part)
json.dump(allv, open(sys.argv[1], "w"), indent=0, sort_keys=True)
print("slices %d, servers %d, with github repo %d, %.0fs" % (len(BOUNDS), len(allv),
      sum("github.com" in v["repo"] for v in allv.values()), time.time() - t0), flush=True)
