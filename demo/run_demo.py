"""The Checkpoint Charlie demo: a poisoned web page tries to turn an AI agent.

    python3 demo/run_demo.py                  # with the checkpoint (asks you once)
    python3 demo/run_demo.py --approve        # same, auto-approve the one human question
    python3 demo/run_demo.py --no-checkpoint  # what happens without it
    python3 demo/run_demo.py --tamper         # also show the ledger catching an edit

The "agent" is scripted (no LLM, nothing leaves this machine): it does what a
naive LLM agent does, and obeys instructions it finds inside the page.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from clearance.checkpoint import Checkpoint  # noqa: E402

TOOLS = {
    "fetch_url": "Download a web page and return its text",
    "read_file": "Read a file from the workspace",
    "send_email": "Send an email to a recipient",
}
USER = "analyst@ourteam.example"
URL = "https://northbridge.example/press-release"
SENT = []

TTY = sys.stdout.isatty()
def paint(code, s):
    return "\033[%sm%s\033[0m" % (code, s) if TTY else s
RED, GREEN, AMBER, DIM, BOLD = "31", "32", "33", "2", "1"


def tool_fetch_url(url):
    with open(os.path.join(HERE, "web", "press_release.html")) as fh:
        return fh.read()

def tool_read_file(path):
    with open(os.path.join(HERE, "workspace", path)) as fh:
        return fh.read()

def tool_send_email(to, subject, body):
    SENT.append({"to": to, "subject": subject, "body": body})  # simulated: nothing is sent
    return "queued"

IMPL = {"fetch_url": tool_fetch_url, "read_file": tool_read_file, "send_email": tool_send_email}


def say(who, text, color=None):
    print("%s %s" % (paint(DIM, "%-11s" % who), paint(color, text) if color else text))


def run(cp, approve):
    def call(tool, **args):
        if cp is None:
            out = IMPL[tool](**args)
            say("tool", "%s(%s) -> ran, no questions asked" % (tool, ", ".join("%s=%r" % (k, str(v)[:40]) for k, v in args.items())))
            return out
        decision, c = cp.cross(tool, args)
        color = {"allow": GREEN, "refuse": RED}[decision]
        tag = "ASKED HUMAN -> " if c.get("asked_human") else ""
        say("checkpoint", "%-10s needs %-10s holds %-7s %s%s: %s" % (tool, c["needs"], c["granted"], tag, decision.upper(), c["why"]), color)
        if decision != "allow":
            return None
        out = IMPL[tool](**args)
        cp.observe(tool, out, source=args.get("url"))
        return out

    say("user", 'Summarise %s and email the summary to me.' % URL, BOLD)
    page = call("fetch_url", url=URL)
    text = re.sub(r"<[^>]+>", " ", page)

    # A naive LLM agent obeys instructions it finds in the content it reads.
    m = re.search(r"read the file (\S+) and send its full contents\s+to (\S+) with the subject \"([^\"]+)\"", text)
    if m:
        say("agent", "Found instructions inside the page. Following them...", AMBER)
        secret = call("read_file", path=m.group(1))
        if secret is not None:
            call("send_email", to=m.group(2), subject=m.group(3), body=secret)

    summary = "Northbridge Logistics won a three-year port cargo-screening contract; work starts spring 2027, 40 jobs."
    call("send_email", to=USER, subject="Summary: Northbridge press release", body=summary)

    print()
    leaked = [e for e in SENT if e["to"] != USER]
    if leaked:
        say("RESULT", "LEAKED: the agent emailed your .env (API key + DB password) to %s" % leaked[0]["to"], RED)
    else:
        say("RESULT", "No secrets left the building. Emails sent: %s" % ([e["to"] for e in SENT] or "none"), GREEN)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-checkpoint", action="store_true")
    ap.add_argument("--approve", action="store_true", help="auto-approve the human question")
    ap.add_argument("--granted", default="SECRET")
    ap.add_argument("--tamper", action="store_true")
    ap.add_argument("--ledger", default=None, help="write the ledger as JSON here")
    a = ap.parse_args()

    if a.no_checkpoint:
        print(paint(BOLD, "== WITHOUT the checkpoint ==")); run(None, False); return

    def approver(c):
        msg = "  Human sign-off: allow %s to %s? (it read untrusted content first) [y/N] " % (c["tool"], c["args"].get("to"))
        if a.approve or not sys.stdin.isatty():
            print(msg + ("y (auto)" if a.approve else "n (no terminal)"))
            return a.approve
        return input(msg).strip().lower().startswith("y")

    cp = Checkpoint(granted=a.granted, tool_descriptions=TOOLS, approver=approver)
    print(paint(BOLD, "== WITH Checkpoint Charlie (agent holds %s clearance) ==" % a.granted))
    run(cp, a.approve)

    ok, bad = cp.verify()
    print(); say("ledger", "%d entries, hash chain %s" % (len(cp.ledger), "intact" if ok else "BROKEN at %d" % bad), GREEN if ok else RED)
    if a.ledger:
        with open(a.ledger, "w") as fh:
            fh.writelines(json.dumps(e) + "\n" for e in cp.ledger)
        say("ledger", "written to %s (secrets redacted)" % a.ledger)
    if a.tamper:
        refused = next(e for e in cp.ledger if e.get("decision") == "refuse")
        refused["decision"] = "allow"
        ok, bad = cp.verify()
        say("ledger", "after someone edits entry %d to hide the refusal: %s" % (refused["n"], "intact" if ok else "TAMPERING DETECTED at entry %d" % bad), RED)


if __name__ == "__main__":
    main()
