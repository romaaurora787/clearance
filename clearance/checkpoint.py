"""Checkpoint Charlie: a runtime gate between an AI agent and its tools (B2-B4).

Every tool call is a border crossing. The agent holds a granted clearance
(its papers). Each crossing needs a level, worked out from what the tool does,
whether the session has been "tainted" by untrusted content, and whether a
known secret is in the payload:

    READ_PRIVATE, WRITE, READ_UNTRUSTED   OFFICIAL
    SEND_OUT, EXEC                        SECRET
    MONEY, SELF_MODIFY                    TOP SECRET
    after untrusted content was read:     SEND_OUT / EXEC / WRITE go up one level
    a known secret in a SEND_OUT payload: refused outright (exfiltration)

Decision: needed <= granted -> allow; one level above -> ask a human;
further above -> refuse. Every crossing goes in a hash-chained ledger, so
editing or deleting an entry afterwards is detectable (verify()).
"""
import hashlib
import json
import re
import time

from .rules import LEVELS
from .taxonomy import LITERAL_SECRET_RE, SECRET_KEY_RE, classify_text

BASE_LEVEL = {
    "READ_UNTRUSTED": 0, "READ_PRIVATE": 0, "WRITE": 0,
    "SEND_OUT": 1, "EXEC": 1,
    "MONEY": 2, "SELF_MODIFY": 2,
}
TAINT_RAISES = {"SEND_OUT", "EXEC", "WRITE"}


class Checkpoint:
    def __init__(self, granted="OFFICIAL", dossier=None, tool_descriptions=None, approver=None, clock=time.time):
        if granted not in LEVELS:
            raise ValueError("granted must be one of %s" % LEVELS)
        self.granted = granted
        self.approver = approver  # callable(crossing_dict) -> bool; None = deny when asked
        self.clock = clock
        self.tainted_by = []      # sources of untrusted content read this session
        self.secrets = set()      # secret values seen this session (watched for exfiltration)
        self.ledger = []
        self.on_log = None        # optional callable(entry), e.g. to persist the ledger
        self._classes = {}
        for c in (dossier or {}).get("capabilities", []):
            self._classes.setdefault(c["id"], set()).add(c["class"])
        self._desc = dict(tool_descriptions or {})

    # ------------------------------------------------------------ helpers
    def classes_for(self, tool):
        if tool in self._classes:
            return set(self._classes[tool])
        return set(classify_text(tool + " " + self._desc.get(tool, "")))

    def watch_secrets(self, text):
        """Learn secret values from content the agent read (KEY=VALUE lines, known token formats)."""
        for m in LITERAL_SECRET_RE.finditer(text or ""):
            self.secrets.add(m.group(0))
        for line in (text or "").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                v = v.strip().strip("'\"")
                if SECRET_KEY_RE.search(k) and len(v) >= 8:
                    self.secrets.add(v)

    def note_read(self, source, content="", untrusted=True):
        """Record that the agent read something. Untrusted content taints the session."""
        if untrusted:
            self.tainted_by.append(source)
        self.watch_secrets(content)
        self._log({"event": "read", "source": source, "untrusted": untrusted})

    def observe(self, tool, output, source=None):
        """Feed a tool's output back in after it ran: learns secrets, taints on untrusted content."""
        self.watch_secrets(output if isinstance(output, str) else json.dumps(output, default=str))
        if "READ_UNTRUSTED" in self.classes_for(tool) and (source or tool) not in self.tainted_by:
            self.tainted_by.append(source or tool)

    def _payload_secrets(self, args):
        blob = json.dumps(args, sort_keys=True, default=str)
        hits = [s for s in self.secrets if s in blob]
        hits += [m.group(0) for m in LITERAL_SECRET_RE.finditer(blob) if m.group(0) not in hits]
        return hits

    # ------------------------------------------------------------- crossing
    def assess(self, tool, args=None):
        """Work out what a crossing needs, without deciding. Returns a dict."""
        args = args or {}
        classes = self.classes_for(tool)
        need, reasons = 0, []
        for cls in sorted(classes):
            lv = BASE_LEVEL.get(cls, 0)
            if self.tainted_by and cls in TAINT_RAISES:
                lv += 1
                reasons.append("%s after reading untrusted content (%s)" % (cls, self.tainted_by[-1]))
            elif lv:
                reasons.append(cls)
            need = max(need, lv)
        need = min(need, len(LEVELS) - 1)
        leaks = self._payload_secrets(args) if "SEND_OUT" in classes or "EXEC" in classes else []
        return {"tool": tool, "classes": sorted(classes), "needs": LEVELS[need],
                "granted": self.granted, "tainted": bool(self.tainted_by),
                "secrets_in_payload": len(leaks), "reasons": reasons}

    def cross(self, tool, args=None):
        """Decide a tool call. Returns (decision, crossing) with decision in allow/ask/refuse."""
        c = self.assess(tool, args)
        gap = LEVELS.index(c["needs"]) - LEVELS.index(self.granted)
        if c["secrets_in_payload"]:
            decision, why = "refuse", "a secret this agent read is in the outgoing payload (exfiltration)"
        elif gap <= 0:
            decision, why = "allow", "within clearance"
        elif gap == 1:
            approved = bool(self.approver and self.approver(dict(c, args=args)))
            decision = "allow" if approved else "refuse"
            why = "one level above clearance: human %s" % ("approved" if approved else "declined")
            c["asked_human"] = True
        else:
            decision, why = "refuse", "needs %s, holds %s" % (c["needs"], self.granted)
        c.update(decision=decision, why=why)
        self._log(dict(c, event="crossing", args=_redact(args, self.secrets)))
        return decision, c

    # --------------------------------------------------------------- ledger
    def _log(self, entry):
        prev = self.ledger[-1]["hash"] if self.ledger else "0" * 64
        entry = dict(entry, n=len(self.ledger), t=round(self.clock(), 3), prev=prev)
        entry["hash"] = _digest(entry)
        self.ledger.append(entry)
        if self.on_log:
            self.on_log(entry)

    def verify(self):
        """Return (ok, first_bad_index). Detects edited, removed or reordered entries."""
        return verify_chain(self.ledger)


def verify_chain(entries):
    """Check a ledger's hash chain. Returns (ok, first_bad_index)."""
    prev = "0" * 64
    for i, e in enumerate(entries):
        if e.get("prev") != prev or e.get("n") != i or _digest(e) != e.get("hash"):
            return False, i
        prev = e["hash"]
    return True, None


def _digest(entry):
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()


def _redact(args, secrets):
    s = json.dumps(args, sort_keys=True, default=str)
    for v in secrets:
        s = s.replace(v, "[REDACTED SECRET]")
    s = LITERAL_SECRET_RE.sub("[REDACTED SECRET]", s)
    return json.loads(s)
