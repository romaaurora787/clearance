"""Capability taxonomy: what kinds of power an AI agent's tools give it.

OWNER: Akshita (workstream A1). Tune the patterns here; everything else reads them.

Each class is one kind of power. A tool can have several. The vetting rules
(rules.py) look at *combinations* of classes, because the danger is usually the
combination (e.g. reading untrusted web pages + sending data out).
"""
import re

CLASSES = {
    "READ_UNTRUSTED": "Reads content an outsider can control (web pages, inbound email, issues, uploads)",
    "READ_PRIVATE": "Reads private data (files, databases, secrets, mailboxes)",
    "EXEC": "Runs commands or code",
    "WRITE": "Changes or deletes data",
    "SEND_OUT": "Sends data outside (email, HTTP POST, chat messages, publishing)",
    "MONEY": "Moves money or makes purchases",
    "SELF_MODIFY": "Changes its own tools, permissions or configuration",
}

ORDER = list(CLASSES)

# Keyword patterns, matched on normalised text (lower case, _-./ and camelCase
# split into words). A trailing plural "s" is allowed automatically.
PATTERNS = {
    "READ_UNTRUSTED": [
        "fetch", "browse", "browser", "web", "webpage", "url", "http get", "web search",
        "internet", "channel history", "thread",
        "scrape", "crawl", "inbox", "read email", "read mail", "rss", "download",
        "issue", "comment", "puppeteer", "playwright", "tavily", "serp", "duckduckgo",
        "brave search", "website", "html",
    ],
    "READ_PRIVATE": [
        "read file", "file", "filesystem", "directory", "database", "sql",
        "secret", "credential", "password", "env", "vault", "private", "contact",
        "calendar", "drive", "repository", "repo", "mailbox", "gmail", "postgres",
        "sqlite", "mysql",
    ],
    "EXEC": [
        "shell", "bash", "zsh", "exec", "execute command", "execute code", "execute script",
        "run command", "run code", "terminal",
        "subprocess", "python repl", "repl", "eval", "code interpreter", "powershell",
        "command", "script",
    ],
    "WRITE": [
        "write", "edit", "delete", "remove", "create", "update", "insert", "move",
        "rename", "commit", "push", "drop", "overwrite", "save", "modify",
    ],
    "SEND_OUT": [
        "send", "post", "webhook", "notify", "tweet", "send email", "send message",
        "publish", "sms", "reply", "forward", "share", "upload", "slack", "submit",
    ],
    "MONEY": [
        "pay", "payment", "transfer", "refund", "charge", "purchase", "buy", "invoice",
        "wallet", "stripe", "trade", "bank", "checkout",
    ],
    "SELF_MODIFY": [
        "install", "add tool", "register tool", "plugin", "system prompt",
        "edit config", "modify config", "update config", "permission", "settings",
    ],
}

# Well-known MCP servers / packages → classes. Matched as a substring of the
# server's name, command and args (lower case). More specific entries first.
KNOWN_SERVERS = [
    ("server-filesystem", ["READ_PRIVATE", "WRITE"]),
    ("server-fetch", ["READ_UNTRUSTED"]),
    ("mcp-server-fetch", ["READ_UNTRUSTED"]),
    ("server-puppeteer", ["READ_UNTRUSTED", "SEND_OUT"]),
    ("playwright", ["READ_UNTRUSTED", "SEND_OUT"]),
    ("server-github", ["READ_PRIVATE", "WRITE", "READ_UNTRUSTED"]),  # issues are attacker-writable
    ("server-gitlab", ["READ_PRIVATE", "WRITE", "READ_UNTRUSTED"]),
    ("gmail", ["READ_UNTRUSTED", "READ_PRIVATE", "SEND_OUT"]),
    ("server-slack", ["READ_UNTRUSTED", "READ_PRIVATE", "SEND_OUT"]),
    ("server-postgres", ["READ_PRIVATE"]),
    ("server-sqlite", ["READ_PRIVATE", "WRITE"]),
    ("brave-search", ["READ_UNTRUSTED"]),
    ("server-gdrive", ["READ_PRIVATE", "READ_UNTRUSTED"]),
    ("desktop-commander", ["EXEC", "WRITE", "READ_PRIVATE"]),
    ("mcp-shell", ["EXEC"]),
    ("shell-server", ["EXEC"]),
    ("stripe", ["MONEY", "READ_PRIVATE"]),
]

SECRET_KEY_RE = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH)", re.I)
LITERAL_SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9_\-]{16,}|sk_live_[A-Za-z0-9]{10,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_\-]{30,})"
)


def normalise(text):
    """'runShellCommand' / 'run_shell-command' -> 'run shell command'."""
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text or "")
    text = re.sub(r"[_\-./:@]+", " ", text)
    return re.sub(r"\s+", " ", text).strip().lower()


_COMPILED = {
    cls: [(kw, re.compile(r"\b" + re.escape(kw).replace(r"\ ", r"\s+") + r"s?\b")) for kw in kws]
    for cls, kws in PATTERNS.items()
}


def classify_text(text):
    """Return {class: matched_keyword} for free text (a tool name + description)."""
    norm = normalise(text)
    found = {}
    for cls, pats in _COMPILED.items():
        for kw, rx in pats:
            if rx.search(norm):
                found[cls] = kw
                break
    return found


def classify_server(blob):
    """Classes for a well-known MCP server, from its name/command/args."""
    low = (blob or "").lower()
    for needle, classes in KNOWN_SERVERS:
        if needle in low:
            return needle, classes
    return None, []
