"""Command line: python -m clearance vet <path> [<path> ...]

  --json FILE         write the dossiers in the shared contract format
  --html FILE         write the one-page personnel-file report
  --fail-above LEVEL  exit 1 if any agent needs more than LEVEL (CI mode)
"""
import argparse
import json
import sys

from .report import render_html
from .rules import LEVELS, vet

COLOR = {"OFFICIAL": "\033[32m", "SECRET": "\033[33m", "TOP SECRET": "\033[31m"}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="clearance", description="Positive vetting for AI agents.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("vet", help="vet one or more agents (a folder or a config file each)")
    v.add_argument("paths", nargs="+")
    v.add_argument("--json")
    v.add_argument("--html")
    v.add_argument("--fail-above", choices=LEVELS)
    a = ap.parse_args(argv)

    dossiers = [vet(p) for p in a.paths]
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
    if a.fail_above:
        worst = max(LEVELS.index(d["clearance"]) for d in dossiers)
        if worst > LEVELS.index(a.fail_above):
            print("FAIL: an agent needs more than %s clearance" % a.fail_above)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
