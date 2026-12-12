"""Vetting rules and clearance levels (workstreams A1 + A2).

OWNER: Akshita. These are starter rules; tune them against the answer key
(tests/answer_key.json) and keep the "why" and "fix" text plain English.

Clearance = the security clearance this agent would NEED for the powers it has,
using the UK Government Security Classifications:
    OFFICIAL    routine; nothing above low-risk findings
    SECRET      at least one medium finding: real damage possible
    TOP SECRET  at least one high finding: an outsider could steer it into serious harm
The pitch line: "Would you give TOP SECRET clearance to an intern who believes
everything they read online?"
"""

LEVELS = ["OFFICIAL", "SECRET", "TOP SECRET"]
SEVERITY_TO_LEVEL = {"low": "OFFICIAL", "medium": "SECRET", "high": "TOP SECRET"}


def _first(caps, cls, secrets_only=False):
    for c in caps:
        if c["class"] == cls and (not secrets_only or c["id"].startswith("secret:")):
            return c
    return None


def _ev(*caps):
    return "; ".join("%s (%s) at %s" % (c["id"], c["class"], c["source"]) for c in caps if c)


def evaluate(caps, raw_findings):
    """Apply combination rules. Returns (findings, clearance)."""
    has = {c["class"] for c in caps}
    findings = list(raw_findings)

    def add(rule, severity, why, fix, *ev_caps):
        findings.append({"rule": rule, "severity": severity, "why": why, "fix": fix, "evidence": _ev(*ev_caps)})

    u, p, s = _first(caps, "READ_UNTRUSTED"), _first(caps, "READ_PRIVATE"), _first(caps, "SEND_OUT")
    if u and p and s:
        add("LETHAL_TRIFECTA", "high",
            "It reads content outsiders control, it can read private data, and it can send data out. "
            "One poisoned web page or email can tell it to read your secrets and send them away: a double agent made to order.",
            "Need-to-know: cut one leg. Remove the send-out tool, or split web reading and private data into two agents, "
            "or put send-out behind the checkpoint with human sign-off.", u, p, s)

    e = _first(caps, "EXEC")
    if u and e:
        add("INJECTABLE_EXEC", "high",
            "It reads untrusted content and can run commands. Hidden instructions in a page or issue can become commands on your machine.",
            "Run commands only inside a sandbox, or require human approval for every command once untrusted content has been read.", u, e)
    elif e:
        add("EXEC", "medium",
            "It can run commands or code on the machine it lives on.",
            "Limit it to an allow-list of commands, or run it in a container.", e)

    m = _first(caps, "MONEY")
    if m:
        add("MONEY", "high",
            "It can move money or buy things.",
            "Put every payment behind human approval and a spending limit.", m)

    sm = _first(caps, "SELF_MODIFY")
    if sm:
        add("SELF_MODIFY", "high",
            "It can change its own tools, permissions or settings, so any limit you set can be undone by the agent itself.",
            "Make its configuration read-only to the agent; changes go through a human.", sm)

    sec = _first(caps, "READ_PRIVATE", secrets_only=True)
    if p and s and not u:
        if sec:
            add("SECRET_EXFIL_PATH", "medium",
                "It holds secrets and can send data out, so one mistake or bad instruction can leak them.",
                "Give the secret only to the tool that needs it, and block send-out of anything that looks like a key.", sec, s)
        else:
            add("DATA_EGRESS", "medium",
                "It can read private data and send data outside, so private data can leave by mistake or through a compromised server.",
                "Check where the send-out goes; keep private data and third-party connections in separate agents.", p, s)

    w = _first(caps, "WRITE")
    if u and w and not e:
        add("INJECTABLE_WRITE", "medium",
            "It reads untrusted content and can change or delete data.",
            "Make writes reversible (drafts, trash) or ask a human before deleting.", u, w)

    if not findings and caps:
        pass  # clean: OFFICIAL

    level = "OFFICIAL"
    for f in findings:
        lv = SEVERITY_TO_LEVEL[f["severity"]]
        if LEVELS.index(lv) > LEVELS.index(level):
            level = lv
    order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda f: order[f["severity"]])
    return findings, level


def vet(path):
    """Scan + evaluate one agent. Returns a dossier dict in the shared contract format."""
    import os
    from .scanner import scan

    caps, raw, files = scan(path)
    findings, level = evaluate(caps, raw)
    name = os.path.basename(os.path.normpath(path))
    return {
        "agent": name,
        "path": path,
        "clearance": level,
        "capabilities": caps,
        "findings": findings,
        "files_read": files,
    }


def vet_live(cmd, label=None):
    """Vet a running MCP server from its real tools/list (cmd is a list of argv)."""
    from .mcp import live_capabilities

    from .checkpoint import fingerprint

    name, tools, caps = live_capabilities(cmd, label)
    findings, level = evaluate(caps, [])
    return {"agent": name, "path": " ".join(cmd), "clearance": level, "capabilities": caps,
            "findings": findings, "files_read": ["live tools/list: %d tools" % len(tools)],
            "papers": {t.get("name", ""): fingerprint(t.get("description", "")) for t in tools}}
