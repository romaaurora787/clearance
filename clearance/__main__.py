"""Command line: python -m clearance vet <path> [<path> ...]

  --json FILE         write the dossiers in the shared contract format
  --html FILE         write the one-page personnel-file report
  --fail-above LEVEL  exit 1 if any agent needs more than LEVEL (CI mode)
"""
import argparse
import json
import shlex
import subprocess
import sys

from .report import render_html
from .rules import LEVELS, vet, vet_live

COLOR = {"OFFICIAL": "\033[32m", "SECRET": "\033[33m", "TOP SECRET": "\033[31m"}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="clearance", description="Positive vetting for AI agents.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("vet", help="vet one or more agents (a folder or a config file each)")
    v.add_argument("paths", nargs="*")
    v.add_argument("--live", action="append", default=[], metavar="CMD",
                   help="start this MCP server command and vet its real tool list (repeatable)")
    v.add_argument("--json")
    v.add_argument("--html")
    v.add_argument("--fail-above", choices=LEVELS)
    v.add_argument("--policy", help="organisation policy JSON: exit 1 if any agent breaks it")
    g = sub.add_parser("guard", help="run an MCP server behind Checkpoint Charlie: clearance guard [opts] -- CMD ...")
    g.add_argument("--granted", choices=LEVELS, default="OFFICIAL", help="clearance the agent holds")
    g.add_argument("--ask", choices=["dialog", "refuse"], default="dialog",
                   help="one level above clearance: ask with a macOS dialog, or refuse")
    g.add_argument("--ledger", help="append every crossing to this JSONL file")
    g.add_argument("--burn-file", help="burn notice: if this file ever exists, revoke the agent's clearance (e.g. touch it to stop a runaway agent)")
    g.add_argument("--papers", help="vetting JSON from `clearance vet --live CMD --json FILE`: pins every tool's papers from vetting")
    g.add_argument("--spend-limit", type=float, help="MONEY calls above this many pounds always need a human")
    g.add_argument("--valid-for", help="day pass: the clearance expires after this long, e.g. 30m, 1h, 8h")
    g.add_argument("--policy", help="organisation policy JSON (caps --granted; sets spend limit, day pass, always-ask)")
    g.add_argument("--agent", help="this agent's name in the policy file")
    g.add_argument("server", nargs=argparse.REMAINDER)
    sv = sub.add_parser("serve", help="run the Double-O Trust Control Room demo site on this laptop")
    sv.add_argument("--port", type=int, default=8765)
    lg = sub.add_parser("ledger", help="verify a guard ledger (JSONL) and optionally render it")
    lg.add_argument("file")
    lg.add_argument("--html")
    a = ap.parse_args(argv)

    if a.cmd == "guard":
        return run_guard(a)
    if a.cmd == "ledger":
        return run_ledger(a)
    if a.cmd == "serve":
        from .web import serve
        serve(a.port)
        return 0
    if not a.paths and not a.live:
        ap.error("give at least one path or --live CMD")
    dossiers = [vet(p) for p in a.paths] + [vet_live(shlex.split(c)) for c in a.live]
    tty = sys.stdout.isatty()
    for d in dossiers:
        lvl = d["clearance"]
        tag = (COLOR[lvl] + lvl + "\033[0m") if tty else lvl
        print("%-28s needs %s  (%d capabilities, %d findings)" % (d["agent"], tag, len(d["capabilities"]), len(d["findings"])))
        for f in d["findings"]:
            print("    [%s] %s: %s" % (f["severity"].upper(), f["rule"], f["why"]))
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(dossiers if len(dossiers) > 1 else dossiers[0], fh, indent=2)
    if a.html:
        with open(a.html, "w") as fh:
            fh.write(render_html(dossiers))
        print("report: " + a.html)
    if a.policy:
        from .policy import check_dossier, load_policy
        pol, bad = load_policy(a.policy), 0
        for d in dossiers:
            for p in check_dossier(pol, d):
                print("POLICY  %s: %s" % (d["agent"], p))
                bad += 1
        if bad:
            return 1
    if a.fail_above:
        worst = max(LEVELS.index(d["clearance"]) for d in dossiers)
        if worst > LEVELS.index(a.fail_above):
            print("FAIL: an agent needs more than %s clearance" % a.fail_above)
            return 1
    return 0


def dialog_approver(c):
    """Ask the human with a native macOS dialog; refuse if unavailable or no answer in 60 s."""
    text = ("Double-O Trust checkpoint: the agent wants to use %s.\n\nNeeds %s clearance, holds %s.%s\n\nArguments: %s"
            % (c["tool"], c["needs"], c["granted"],
               "\nIt has read untrusted content this session." if c["tainted"] else "",
               json.dumps(c.get("args", {}))[:300]))
    script = 'display dialog %s with title "Checkpoint Charlie" buttons {"Refuse", "Allow"} default button "Refuse" giving up after 60' % json.dumps(text, ensure_ascii=False)
    try:
        out = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=70).stdout
    except Exception:
        return False
    return "button returned:Allow" in out and "gave up:true" not in out


def run_ledger(a):
    from .checkpoint import verify_chain
    from .report import render_ledger

    with open(a.file) as fh:
        entries = [json.loads(l) for l in fh if l.strip()]
    ok, bad = verify_chain(entries)
    refused = sum(e.get("decision") == "refuse" for e in entries)
    print("%d entries, %d refused; hash chain %s" % (len(entries), refused, "intact" if ok else "BROKEN at entry %d" % bad))
    if a.html:
        with open(a.html, "w") as fh:
            fh.write(render_ledger(entries, ok, bad))
        print("report: " + a.html)
    return 0 if ok else 1


def parse_duration(text):
    """'90s', '30m', '1h', '2d' or a plain number of seconds -> seconds (None if empty)."""
    if not text:
        return None
    unit = {"s": 1, "m": 60, "h": 3600, "d": 86400}.get(text[-1].lower())
    return float(text[:-1]) * unit if unit else float(text)


def run_guard(a):
    from .checkpoint import Checkpoint
    from .mcp import guard

    server = a.server[1:] if a.server[:1] == ["--"] else a.server
    if not server:
        print("usage: clearance guard [--granted LEVEL] -- <server command>", file=sys.stderr)
        return 2
    dossier = None
    if a.papers:
        with open(a.papers) as fh:
            dossier = json.load(fh)
        if isinstance(dossier, list):
            dossier = dossier[0]
    opts = {"granted": a.granted, "spend_limit": a.spend_limit, "valid_for": parse_duration(a.valid_for)}
    if a.policy:
        from .policy import checkpoint_options, load_policy
        opts = checkpoint_options(load_policy(a.policy), a.agent, a.granted)
    cp = Checkpoint(approver=dialog_approver if a.ask == "dialog" else None, dossier=dossier, **opts)
    if a.ledger:
        def persist(entry):
            with open(a.ledger, "a") as fh:
                fh.write(json.dumps(entry) + "\n")
        cp.on_log = persist
    return guard(server, cp, burn_file=a.burn_file)


if __name__ == "__main__":
    sys.exit(main())
