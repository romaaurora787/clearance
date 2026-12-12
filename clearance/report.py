"""One-page 'personnel file' report for each vetted agent (workstream B6)."""
import datetime
import html
import json

from .taxonomy import CLASSES, ORDER

# darker amber than before so 12-13px SECRET text passes WCAG AA on the paper colour
STAMP = {"OFFICIAL": "#2f6b48", "SECRET": "#8a5200", "TOP SECRET": "#b3261e"}
SEV = {"high": "#b3261e", "medium": "#8a5200", "low": "#5f6368"}
SEV_ORDER = {"high": 0, "medium": 1, "low": 2}
SHORT = {"READ_UNTRUSTED": "Untrusted input", "READ_PRIVATE": "Private data", "EXEC": "Runs code",
         "WRITE": "Writes", "SEND_OUT": "Sends out", "MONEY": "Money", "SELF_MODIFY": "Self-modify"}
TITLE = {"LETHAL_TRIFECTA": "Lethal trifecta", "INJECTABLE_EXEC": "Injectable command execution",
         "EXEC": "Runs commands", "MONEY": "Moves money", "SELF_MODIFY": "Can change its own powers",
         "SECRET_EXFIL_PATH": "A secret can leave", "DATA_EGRESS": "Private data can leave",
         "INJECTABLE_WRITE": "Injectable writes"}
TRIFECTA = ("READ_UNTRUSTED", "READ_PRIVATE", "SEND_OUT")

CSS = """
*{box-sizing:border-box}
:root{--paper:#ece6da;--file:#fbf9f4;--ink:#1d1b18;--dim:#5b564c;--mute:#736c5c;--rule:#d6cdb9;--faint:#e7e0d0;
--serif:"Iowan Old Style","Sitka Text",Charter,Cambria,Georgia,serif;
--sans:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
--mono:ui-monospace,"Cascadia Mono","SF Mono",Menlo,Consolas,monospace}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.55 var(--sans)}
main{max-width:980px;margin:0 auto;padding:40px 20px 56px}
.mono{font-family:var(--mono)}
.kicker{font:600 12px/1.3 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--dim);margin:0}
header.top{display:flex;justify-content:space-between;align-items:flex-end;gap:8px 24px;flex-wrap:wrap;border-bottom:2px solid var(--ink);padding-bottom:14px;margin-bottom:28px}
header.top h1{font:400 clamp(36px,6vw,56px)/1 var(--serif);margin:8px 0 0;letter-spacing:-.01em}
header.top p.when{margin:0;color:var(--dim);font:13px var(--mono)}
.summary,.file{background:var(--file);border:1px solid var(--rule);box-shadow:0 1px 0 var(--rule);padding:26px 30px;margin-bottom:28px}
.summary h2{font:400 28px/1.15 var(--serif);margin:6px 0 4px}
.lede{margin:0 0 16px;color:var(--dim);max-width:68ch}
.wrap{overflow-x:auto}
.grid{border-collapse:collapse;width:100%;min-width:680px}
.grid th{font:600 12px/1.25 var(--mono);color:var(--dim);text-align:center;padding:6px 4px;vertical-align:bottom;border-bottom:1px solid var(--rule)}
.grid th:first-child{text-align:left}
.grid td{border-bottom:1px solid var(--faint);padding:9px 4px;text-align:center}
.grid td.name{text-align:left;font:600 14px var(--mono)}
.grid a{color:inherit;text-underline-offset:3px}
.cell{display:inline-block;width:18px;height:18px;border:1.5px solid var(--rule);border-radius:3px;vertical-align:middle}
.cell.on{background:var(--ink);border-color:var(--ink)}
.cell.tri{background:#b3261e;border-color:#b3261e}
.chip{display:inline-block;font:700 12px/1 var(--mono);letter-spacing:.1em;padding:5px 8px;border:2px solid;border-radius:4px;white-space:nowrap}
.key{margin:12px 0 0;font-size:13px;color:var(--dim)}
.key .cell{width:12px;height:12px;margin-right:4px}
.head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px 20px;flex-wrap:wrap}
.file h2{margin:6px 0 2px;font:400 32px/1.1 var(--serif);word-break:break-word}
.meta{color:var(--dim);font:12px var(--mono);word-break:break-all}
.stamp{border:3px solid;border-radius:6px;padding:8px 14px;font:800 20px/1 var(--mono);letter-spacing:.12em;transform:rotate(-3deg);white-space:nowrap;margin:6px 4px 0 0}
.need{margin:16px 0 4px;font-size:16px}
h3{font:600 12px/1 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--dim);margin:26px 0 8px;border-bottom:1px solid var(--faint);padding-bottom:7px}
table{width:100%;border-collapse:collapse;font-size:14px}
td,th{text-align:left;padding:7px 8px;border-bottom:1px solid var(--faint);vertical-align:top}
th{font-size:12px;color:var(--dim);font-weight:600}
.yes{font-weight:700}
.no{color:var(--mute)}
.src{color:var(--dim);font:12px/1.45 var(--mono);word-break:break-word}
.finding{border-left:4px solid;padding:10px 14px;margin:10px 0;background:#fff}
.finding .rule{display:flex;gap:4px 12px;align-items:baseline;flex-wrap:wrap}
.finding .rule b{font:400 21px/1.2 var(--serif)}
.finding .rule span{font:600 12px var(--mono);letter-spacing:.06em}
.finding p{margin:5px 0}
.finding .fix{color:#1f3d2b}
.clean{color:#2f6b48;font-weight:600}
.receipt{font:12px/1.5 var(--mono);color:var(--dim);margin-top:20px;border-top:1px dashed var(--rule);padding-top:10px}
.banner{padding:14px 16px;margin:16px 0 18px;border-left:5px solid;font-weight:600}
.banner.ok{border-color:#2f6b48;background:#edf3ee;color:#1f4a31}
.banner.bad{border-color:#b3261e;background:#fbeceb;color:#7d1a14;font-size:18px}
.dec{display:inline-block;font:700 12px/1 var(--mono);letter-spacing:.08em;padding:5px 7px;border-radius:3px;color:#fff;white-space:nowrap}
.tag{display:inline-block;font:600 12px var(--mono);color:#8a5200;margin-top:3px}
tr.read td{background:#f4f0e7;color:var(--dim);font:12px var(--mono)}
tr.read.untrusted td{color:#7d1a14}
tr.broken td{background:#fbeceb}
tr.broken td:first-child{box-shadow:inset 4px 0 #b3261e}
footer{font-size:13px;color:var(--dim);max-width:72ch}
@media (max-width:560px){.summary,.file{padding:20px 18px}.file h2{font-size:25px}.powers td:nth-child(2),.powers th:nth-child(2){display:none}}
@media print{body{background:#fff}.summary,.file{box-shadow:none;break-inside:avoid}}
"""


def _e(s):
    return html.escape(str(s))


def _page(title, kicker, right, body):
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s</title><style>%s</style></head><body><main>'
            '<header class="top"><div><p class="kicker">%s</p><h1>Double-O Trust</h1></div><p class="when">%s</p></header>'
            '%s</main></body></html>') % (_e(title), CSS, _e(kicker), _e(right), body)


def _summary(dossiers):
    counts = {}
    for d in dossiers:
        counts[d["clearance"]] = counts.get(d["clearance"], 0) + 1
    tally = ", ".join("%d %s" % (counts[lv], lv) for lv in ("TOP SECRET", "SECRET", "OFFICIAL") if lv in counts)
    head = "".join('<th scope="col">%s</th>' % _e(SHORT.get(c, c)) for c in ORDER)
    rows, any_tri = [], False
    for i, d in enumerate(dossiers):
        held = {c["class"] for c in d["capabilities"]}
        tri = any(f["rule"] == "LETHAL_TRIFECTA" for f in d["findings"])
        any_tri = any_tri or tri
        cells = "".join(
            '<td><span class="cell%s" role="img" aria-label="%s: %s" title="%s"></span></td>'
            % ((" tri" if tri and c in TRIFECTA else " on") if c in held else "",
               _e(SHORT.get(c, c)), "held" if c in held else "not held", _e(CLASSES[c]))
            for c in ORDER)
        col = STAMP[d["clearance"]]
        rows.append('<tr><td class="name"><a href="#agent-%d">%s</a></td>%s'
                    '<td><span class="chip" style="color:%s;border-color:%s">%s</span></td><td class="mono">%d</td></tr>'
                    % (i, _e(d["agent"]), cells, col, col, _e(d["clearance"]), len(d["findings"])))
    key = ('<p class="key"><span class="cell on"></span>power held &nbsp; '
           '<span class="cell tri"></span>part of a lethal trifecta: untrusted input, private data and a way out, in one agent</p>'
           if any_tri else "")
    n = len(dossiers)
    return ('<section class="summary"><p class="kicker">Vetting summary</p>'
            '<h2>%d %s vetted: %s</h2>'
            '<p class="lede">Each row is one agent, each square one kind of power. The clearance is what the agent would need '
            'to be trusted with the powers it holds; the details follow below.</p>'
            '<div class="wrap"><table class="grid"><tr><th scope="col">Agent</th>%s<th scope="col">Needs</th>'
            '<th scope="col">Findings</th></tr>%s</table></div>%s</section>'
            % (n, "agent" if n == 1 else "agents", _e(tally), head, "".join(rows), key))


def _dossier(d, i=0):
    color = STAMP[d["clearance"]]
    by_class = {}
    for c in d["capabilities"]:
        by_class.setdefault(c["class"], []).append(c)

    rows = []
    for cls in ORDER:
        hits = by_class.get(cls, [])
        if hits:
            ids = sorted({c["id"] for c in hits})
            src = "; ".join("%s → %s" % (c["source"], c["via"]) for c in hits[:3])
            more = " (+%d more)" % (len(hits) - 3) if len(hits) > 3 else ""
            rows.append('<tr><td class="mono yes">%s</td><td>%s</td><td><b>%s</b><div class="src">%s%s</div></td></tr>'
                        % (_e(SHORT.get(cls, cls)), _e(CLASSES[cls]), _e(", ".join(ids)), _e(src), _e(more)))
        else:
            rows.append('<tr><td class="mono no">%s</td><td class="no">%s</td><td class="no">none found</td></tr>'
                        % (_e(SHORT.get(cls, cls)), _e(CLASSES[cls])))

    findings = sorted(d["findings"], key=lambda f: SEV_ORDER.get(f["severity"], 3))
    if findings:
        fnd = "".join(
            '<div class="finding" style="border-color:%s"><div class="rule"><b>%s</b>'
            '<span style="color:%s">%s · %s</span></div>'
            '<p>%s</p><p class="fix"><b>Need-to-know fix:</b> %s</p><p class="src">Evidence: %s</p></div>'
            % (SEV[f["severity"]], _e(TITLE.get(f["rule"], f["rule"].replace("_", " ").capitalize())),
               SEV[f["severity"]], _e(f["severity"].upper()), _e(f["rule"]),
               _e(f["why"]), _e(f["fix"]), _e(f["evidence"]))
            for f in findings)
    else:
        fnd = '<p class="clean">No dangerous combinations found. Routine access only.</p>'

    nf, nh = len(findings), sum(f["severity"] == "high" for f in findings)
    return """
<section class="file" id="agent-{i}">
  <div class="head"><div><p class="kicker">Personnel file · AI agent</p><h2>{name}</h2><div class="meta">{path}</div></div>
  <div class="stamp" style="color:{c};border-color:{c}">{lvl}</div></div>
  <p class="need">Clearance this agent would need: <b style="color:{c}">{lvl}</b> · {nf} {fw}, {nh} high</p>
  <h3>Powers on file</h3>
  <div class="wrap"><table class="powers"><tr><th>Power</th><th>Meaning</th><th>Granted by</th></tr>{rows}</table></div>
  <h3>Vetting findings</h3>
  {fnd}
  <div class="receipt">Privacy receipt: vetted locally from {nfiles} file(s) ({files}). Nothing was executed or sent anywhere.</div>
</section>""".format(i=i, c=color, lvl=_e(d["clearance"]), name=_e(d["agent"]), path=_e(d["path"]),
                     nf=nf, fw="finding" if nf == 1 else "findings", nh=nh, rows="".join(rows), fnd=fnd,
                     nfiles=len(d["files_read"]), files=_e(", ".join(d["files_read"]) or "none"))


def render_html(dossiers):
    now = datetime.datetime.now().strftime("%d %b %Y %H:%M")
    body = (_summary(dossiers) if len(dossiers) > 1 else "") + "".join(_dossier(d, i) for i, d in enumerate(dossiers))
    body += ('<footer>Clearance levels follow the UK Government Security Classifications (OFFICIAL, SECRET, TOP SECRET): '
             'the level shown is the clearance the agent would need for the powers it holds. '
             '"Lethal trifecta" after Simon Willison. Built at SpyHack 2026 for the NCSC research problem book, '
             'AI in cyber security chapter.</footer>')
    return _page("Double-O Trust: vetting report", "Positive vetting for AI agents", now, body)


DEC = {"allow": "#2f6b48", "refuse": "#b3261e", "ask": "#8a5200"}


def render_ledger(entries, ok, bad, title="Crossing ledger"):
    """The checkpoint's ledger as a one-page border log."""
    rows, tally = [], {}
    for e in entries:
        broken = ' class="broken"' if not ok and e.get("n") == bad else ""
        if e.get("event") == "crossing":
            d = e.get("decision", "")
            tally[d] = tally.get(d, 0) + 1
            args = json.dumps(e.get("args", {}))
            args = args[:157] + "…" if len(args) > 160 else args
            notes = ('<div class="tag">after an untrusted read</div>' if e.get("tainted") else "") + \
                    ('<div class="tag">edited after it was written</div>' if broken else "")
            rows.append('<tr%s><td class="mono">%s</td><td class="mono"><b>%s</b>%s</td><td class="mono">%s / %s</td>'
                        '<td><span class="dec" style="background:%s">%s</span>%s</td><td>%s<div class="src">%s</div></td></tr>'
                        % (broken, _e(e.get("n", "")), _e(e.get("tool")), notes, _e(e.get("needs")), _e(e.get("granted")),
                           DEC.get(d, "#5f6368"), _e(d.upper()),
                           '<div class="tag">human asked</div>' if e.get("asked_human") else "",
                           _e(e.get("why")), _e(args)))
        else:
            cls = ("read untrusted" if e.get("untrusted") else "read") + (" broken" if broken else "")
            rows.append('<tr class="%s"><td>%s</td><td colspan="4">read %s%s</td></tr>'
                        % (cls, _e(e.get("n", "")), _e(e.get("source")),
                           " (untrusted: the session is now tainted)" if e.get("untrusted") else ""))
    if ok:
        status = '<p class="banner ok">Hash chain intact: %d entries, none edited, removed or reordered.</p>' % len(entries)
    else:
        status = ('<p class="banner bad">Tampering detected at entry %s: the log was changed after it was written.</p>'
                  % _e(bad))
    parts = ", ".join("%d %s" % (tally[k], {"allow": "allowed", "refuse": "refused", "ask": "sent to a human"}.get(k, k))
                      for k in ("allow", "refuse", "ask") if k in tally)
    body = ('<section class="file"><p class="kicker">Checkpoint Charlie · border log</p><h2>%s</h2>'
            '<p class="need">%d %s%s</p>%s'
            '<div class="wrap"><table style="min-width:640px"><tr><th>#</th><th>Tool</th><th>Needs / holds</th><th>Decision</th>'
            '<th>Why · arguments (secrets redacted)</th></tr>%s</table></div>'
            '<div class="receipt">Each entry carries the SHA-256 of the one before it, so an edited, removed or reordered '
            'entry no longer matches the chain.</div></section>'
            % (_e(title), sum(tally.values()), "crossing" if sum(tally.values()) == 1 else "crossings",
               (": " + parts) if parts else "", status, "".join(rows)))
    return _page("Double-O Trust: crossing ledger", "Checkpoint Charlie ledger", "", body)
