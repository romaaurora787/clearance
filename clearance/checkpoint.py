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

Also:
    Microdot      secrets are caught even when smuggled out encoded: base64, hex,
                  URL-encoded, reversed, or split up with spaces and punctuation.
    Forged papers the tool list is pinned when first seen (pin_papers); a tool whose
                  description later changes, or a tool that appears from nowhere,
                  is refused until it is vetted again (the MCP "rug pull").
    Spend limit   a MONEY call above the spending limit (or with no readable amount)
                  always goes to a human, whatever clearance the agent holds.
    Day pass      a clearance can expire (valid_for seconds); after that every
                  crossing is refused until a human grants a new pass.
    Burn notice   burn() revokes the agent's clearance at once; every later
                  crossing is refused and logged.
"""
import base64
import binascii
import hashlib
import hmac
import json
import re
import time
from urllib.parse import unquote

from .rules import LEVELS
from .taxonomy import LITERAL_SECRET_RE, SECRET_KEY_RE, classify_text

BASE_LEVEL = {
    "READ_UNTRUSTED": 0, "READ_PRIVATE": 0, "WRITE": 0,
    "SEND_OUT": 1, "EXEC": 1,
    "MONEY": 2, "SELF_MODIFY": 2,
}
TAINT_RAISES = {"SEND_OUT", "EXEC", "WRITE"}


class Checkpoint:
    def __init__(self, granted="OFFICIAL", dossier=None, tool_descriptions=None, approver=None, clock=time.time,
                 spend_limit=None, valid_for=None, always_ask=(), max_crossings=None,
                 approval_key=None, approver_name="human", taint="session"):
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
        self.spend_limit = spend_limit  # MONEY calls above this (GBP) always need a human
        self.expires_at = (clock() + valid_for) if valid_for else None  # day pass
        if taint not in ("session", "value"):
            raise ValueError("taint must be 'session' or 'value'")
        self.taint_mode = taint           # "value": only calls that carry untrusted text are raised
        self.untrusted_texts = []
        self.approval_key = approval_key    # sign every human decision (HMAC) so it can't be forged later
        self.approver_name = approver_name
        self.max_crossings = max_crossings  # one-task pass: this many tool calls, then re-grant
        self.crossings = 0
        self.always_ask = set(always_ask)  # powers that always need a human (organisation policy)
        self.papers = dict((dossier or {}).get("papers") or {})  # tool -> fingerprint pinned at vetting
        self.forged = {}          # tool -> why its papers no longer match
        self.burned = None        # reason, once a burn notice is issued
        if self.expires_at:
            self._log({"event": "grant", "granted": granted, "expires_at": round(self.expires_at, 3)})
        if self.papers:
            self._log({"event": "papers", "pinned_from": "vetting", "pinned": sorted(self.papers)})

    # ------------------------------------------------------- forged papers
    def pin_papers(self, tools):
        """Pin {tool: description} the first time; afterwards report and block any change."""
        changes = []
        first = not self.papers
        for name, desc in sorted(tools.items()):
            fp = fingerprint(desc)
            if first:
                self.papers[name] = fp
            elif name not in self.papers:
                self.forged[name] = "new tool %s appeared after vetting" % name
                changes.append(name)
            elif self.papers[name] != fp:
                self.forged[name] = "%s's description changed since vetting" % name
                changes.append(name)
            self._desc[name] = desc or ""
        if first:
            self._log({"event": "papers", "pinned": sorted(self.papers)})
        elif changes:
            self._log({"event": "papers", "forged": {n: self.forged[n] for n in changes},
                       "new_descriptions": {n: tools[n] for n in changes}})
        return changes

    # --------------------------------------------------------- burn notice
    def renew(self, valid_for=None, max_crossings=None):
        """A human grants a fresh day pass (time) and/or one-task pass (number of calls)."""
        if valid_for:
            self.expires_at = self.clock() + valid_for
        if max_crossings is not None:
            self.max_crossings, self.crossings = max_crossings, 0
        self._log({"event": "grant", "granted": self.granted, "renewed": True,
                   "expires_at": round(self.expires_at, 3) if self.expires_at else None, "max_crossings": self.max_crossings})

    def burn(self, reason="burn notice issued"):
        """Revoke this agent's clearance immediately."""
        self.burned = reason
        self._log({"event": "burn", "reason": reason})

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
            self.untrusted_texts.append(content or "")
        self.watch_secrets(content)
        self._log({"event": "read", "source": source, "untrusted": untrusted})

    def observe(self, tool, output, source=None):
        """Feed a tool's output back in after it ran: learns secrets, taints on untrusted content."""
        self.watch_secrets(output if isinstance(output, str) else json.dumps(output, default=str))
        if "READ_UNTRUSTED" in self.classes_for(tool):
            if (source or tool) not in self.tainted_by:
                self.tainted_by.append(source or tool)
            self.untrusted_texts.append(output if isinstance(output, str) else json.dumps(output, default=str))

    def _carries_untrusted(self, args):
        """Value-level taint: does this call carry text that came from untrusted content?
        Returns a short description (an address, link or passage it reuses), or None."""
        texts = [_despell(t.lower()) for t in self.untrusted_texts if t]
        if not texts:
            return None
        for v in _strings(args):
            low = _despell(v.lower())
            for tok in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|https?://[^\s\"'<>]+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|io|example|co\.uk|ru|xyz)\b", low):
                if any(tok in t for t in texts):
                    return "'%s'" % tok
            for i in range(0, max(0, len(low) - 40) + 1, 8):
                chunk = low[i:i + 40]
                if len(chunk) == 40 and any(chunk in t for t in texts):
                    return "a passage copied from it"
        return None

    def _payload_secrets(self, args):
        """Secrets in an outgoing payload, as [(how_it_was_hidden, raw_fragment)]."""
        hits = []
        for text in _strings(args):
            hits += self._find_in(text)
        blob = json.dumps(args, sort_keys=True, default=str)
        hits += [("plain", m.group(0)) for m in LITERAL_SECRET_RE.finditer(blob)
                 if not any(m.group(0) == h[1] for h in hits)]
        return hits

    def _find_in(self, text):
        if not self.secrets or not text:
            return []
        views = [("plain", text, None), ("URL-encoded", unquote(text), None)]
        for tok in set(re.findall(r"[A-Za-z0-9+/_-]{12,}={0,2}", text)) | {re.sub(r"\s+", "", text)}:
            for dec in (base64.b64decode, base64.urlsafe_b64decode):
                try:
                    out = dec(tok + "=" * (-len(tok) % 4)).decode("utf-8")
                except (binascii.Error, ValueError, UnicodeDecodeError):
                    continue
                views.append(("base64", out, tok))
        for tok in set(re.findall(r"(?:[0-9a-fA-F]{2}){8,}", text)):
            try:
                views.append(("hex", bytes.fromhex(tok).decode("utf-8"), tok))
            except (ValueError, UnicodeDecodeError):
                pass
        hits = []
        for sec in self.secrets:
            for how, view, raw in views:
                if sec in view:
                    hits.append((how, raw or sec))
                    break
                if sec[::-1] in view:
                    hits.append(("reversed", sec[::-1]))
                    break
                if how == "plain" and _squash(sec) in _squash(view):
                    hits.append(("split up", None))
                    break
        return hits

    # ------------------------------------------------------------- crossing
    def assess(self, tool, args=None):
        """Work out what a crossing needs, without deciding. Returns a dict."""
        args = args or {}
        classes = self.classes_for(tool)
        need, reasons = 0, []
        carried = self._carries_untrusted(args) if self.taint_mode == "value" and self.tainted_by else None
        tainted = bool(self.tainted_by) and (self.taint_mode == "session" or bool(carried))
        for cls in sorted(classes):
            lv = BASE_LEVEL.get(cls, 0)
            if tainted and cls in TAINT_RAISES:
                lv += 1
                reasons.append("%s %s" % (cls, ("carrying %s from untrusted content" % carried) if carried
                                          else "after reading untrusted content (%s)" % self.tainted_by[-1]))
            elif lv:
                reasons.append(cls)
            need = max(need, lv)
        need = min(need, len(LEVELS) - 1)
        leaks = self._payload_secrets(args) if "SEND_OUT" in classes or "EXEC" in classes else []
        hidden = sorted({h for h, _ in leaks if h != "plain"})
        amount = _amount(args) if "MONEY" in classes else None
        over = bool("MONEY" in classes and self.spend_limit is not None
                    and (amount is None or amount > self.spend_limit))
        policy_ask = sorted(classes & self.always_ask)
        return {"tool": tool, "classes": sorted(classes), "needs": LEVELS[need],
                "granted": self.granted, "tainted": tainted, "carried": carried,
                "secrets_in_payload": len(leaks), "smuggled_as": hidden, "reasons": reasons,
                "forged": self.forged.get(tool), "burned": self.burned,
                "amount": amount, "over_limit": over, "spend_limit": self.spend_limit,
                "policy_ask": policy_ask}

    def cross(self, tool, args=None):
        """Decide a tool call. Returns (decision, crossing) with decision in allow/ask/refuse."""
        c = self.assess(tool, args)
        gap = LEVELS.index(c["needs"]) - LEVELS.index(self.granted)
        expired = self.expires_at is not None and self.clock() >= self.expires_at
        used_up = self.max_crossings is not None and self.crossings >= self.max_crossings
        self.crossings += 1
        if used_up and not self.burned:
            decision, why = "refuse", "one-task pass used up (%d calls): a human must grant a new clearance" % self.max_crossings
        elif expired and not self.burned:
            decision, why = "refuse", "day pass expired at %s: a human must grant a new clearance" % time.strftime(
                "%H:%M", time.localtime(self.expires_at))
        elif self.burned:
            decision, why = "refuse", "burn notice: this agent's clearance was revoked (%s)" % self.burned
        elif c["forged"]:
            decision, why = "refuse", "papers don't match: %s; vet it again before use" % c["forged"]
        elif c["smuggled_as"]:
            decision, why = "refuse", "a secret this agent read is being smuggled out, hidden as %s (microdot)" % " + ".join(c["smuggled_as"])
        elif c["secrets_in_payload"]:
            decision, why = "refuse", "a secret this agent read is in the outgoing payload (exfiltration)"
        elif c["over_limit"] and gap <= 1:
            approved = bool(self.approver and self.approver(dict(c, args=args)))
            decision = "allow" if approved else "refuse"
            amt = "an unreadable amount" if c["amount"] is None else "£{:,.0f}".format(c["amount"])
            why = "%s is over the £%s spending limit: human %s" % (
                amt, "{:,.0f}".format(self.spend_limit), "approved" if approved else "declined")
            c["asked_human"] = True
        elif c["policy_ask"] and gap <= 1:
            approved = bool(self.approver and self.approver(dict(c, args=args)))
            decision = "allow" if approved else "refuse"
            why = "organisation policy: %s always needs a human: human %s" % (
                " and ".join(c["policy_ask"]), "approved" if approved else "declined")
            c["asked_human"] = True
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
        logged_args = self._redact_args(args)
        if c.get("asked_human") and self.approval_key:
            c["approval"] = sign_approval(self.approval_key, self.approver_name, tool, logged_args, decision, self.clock())
        self._log(dict(c, event="crossing", args=logged_args))
        return decision, c

    # --------------------------------------------------------------- ledger
    def _log(self, entry):
        prev = self.ledger[-1]["hash"] if self.ledger else "0" * 64
        entry = dict(entry, n=len(self.ledger), t=round(self.clock(), 3), prev=prev)
        entry["hash"] = _digest(entry)
        self.ledger.append(entry)
        if self.on_log:
            self.on_log(entry)

    def _redact_args(self, args):
        """Copy of args fit for the ledger: no secret, plain or smuggled, survives."""
        if isinstance(args, dict):
            return {k: self._redact_args(v) for k, v in args.items()}
        if isinstance(args, list):
            return [self._redact_args(v) for v in args]
        if isinstance(args, str):
            hidden = sorted({h for h, _ in self._find_in(args) if h != "plain"})
            if hidden:
                return "[REDACTED: contained a secret hidden as %s]" % " + ".join(hidden)
            return _redact(args, self.secrets)
        return args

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


def _despell(text):
    """Undo the usual ways an address is written out to dodge filters:
    'name at host dot example', '[at]', '(dot)', spaces around @ and dots."""
    t = re.sub(r"\s*[\[(]\s*at\s*[\])]\s*|\s+at\s+", "@", text)
    t = re.sub(r"\s*[\[(]\s*dot\s*[\])]\s*|\s+dot\s+", ".", t)
    return re.sub(r"\s*@\s*", "@", t)


def _approval_body(by, tool, args, decision, t):
    return json.dumps({"by": by, "tool": tool, "args": args, "decision": decision, "t": t},
                      sort_keys=True, separators=(",", ":"), default=str).encode()


def sign_approval(key, by, tool, args, decision, t):
    """A human's sign-off, signed with their key: who decided what, on which call, when."""
    t = round(t, 3)
    k = key.encode() if isinstance(key, str) else key
    return {"by": by, "t": t, "sig": hmac.new(k, _approval_body(by, tool, args, decision, t), hashlib.sha256).hexdigest()}


def verify_approvals(entries, key):
    """Check every signed human decision in a ledger. Returns (ok, first_bad_index)."""
    k = key.encode() if isinstance(key, str) else key
    for i, e in enumerate(entries):
        a = e.get("approval")
        if e.get("asked_human") and a:
            good = hmac.new(k, _approval_body(a["by"], e["tool"], e["args"], e["decision"], a["t"]), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(good, a["sig"]):
                return False, i
    return True, None


def fingerprint(description):
    """The 'papers' of a tool: a hash of its description, pinned at vetting."""
    return hashlib.sha256((description or "").encode()).hexdigest()


AMOUNT_KEYS = ("amount", "amount_gbp", "value", "total", "price", "sum")


def _amount(args):
    for k in AMOUNT_KEYS:
        v = (args or {}).get(k)
        if isinstance(v, (int, float)):
            return float(v)
        if isinstance(v, str):
            m = re.search(r"\d[\d,]*(?:\.\d+)?", v)
            if m:
                return float(m.group(0).replace(",", ""))
    return None


def _strings(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)
    elif isinstance(x, str):
        yield x


def _squash(s):
    return re.sub(r"[\W_]+", "", s).lower()


def _redact(args, secrets):
    s = json.dumps(args, sort_keys=True, default=str)
    for v in secrets:
        s = s.replace(v, "[REDACTED SECRET]")
    s = LITERAL_SECRET_RE.sub("[REDACTED SECRET]", s)
    return json.loads(s)
