"""One-page 'personnel file' report for each vetted agent (workstream B6)."""
import datetime
import html
import json

from .taxonomy import CLASSES, ORDER

STAMP = {"OFFICIAL": "#3d6b4f", "SECRET": "#b26a00", "TOP SECRET": "#b3261e"}
SEV = {"high": "#b3261e", "medium": "#b26a00", "low": "#5f6368"}

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#e9e4d8;color:#1f1d1a;font:15px/1.5 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:920px;margin:32px auto;padding:0 16px}
.mono{font-family:"SF Mono",Menlo,Consolas,"Courier New",monospace}
header.top{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:16px}
header.top h1{font-size:20px;letter-spacing:.08em;margin:0}
header.top p{margin:0;color:#5b564c;font-size:13px}
.file{background:#fbf8f1;border:1px solid #cfc6b3;border-radius:4px;padding:28px 32px;margin-bottom:28px;position:relative;box-shadow:0 1px 0 #cfc6b3}
.file h2{margin:0 0 2px;font-size:24px}
.meta{color:#5b564c;font-size:13px}
.stamp{position:absolute;top:24px;right:28px;border:3px solid;border-radius:6px;padding:6px 14px;font-weight:800;letter-spacing:.12em;font-size:20px;transform:rotate(-4deg)}
.need{margin:18px 0 4px;font-size:15px}
h3{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#5b564c;margin:24px 0 8px;border-bottom:1px solid #e0d8c6;padding-bottom:4px}
table{width:100%;border-collapse:collapse;font-size:14px}
td,th{text-align:left;padding:6px 8px;border-bottom:1px solid #eee6d4;vertical-align:top}
th{font-size:12px;color:#5b564c;font-weight:600}
.yes{font-weight:700}
.no{color:#a39c8d}
.src{color:#5b564c;font-size:12px}
.finding{border-left:4px solid;padding:8px 12px;margin:10px 0;background:#fff}
.finding .rule{font-weight:700;font-size:13px;letter-spacing:.04em}
.finding p{margin:4px 0}
.finding .fix{color:#1f3d2b}
.finding .ev{color:#5b564c;font-size:12px;word-break:break-word}
.clean{color:#3d6b4f;font-weight:600}
.receipt{font-size:12px;color:#5b564c;margin-top:20px;border-top:1px dashed #cfc6b3;padding-top:10px}
footer{font-size:12px;color:#5b564c;margin:8px 0 40px}
@media print{body{background:#fff}.file{box-shadow:none;break-inside:avoid}}
"""


def _e(s):
    return html.escape(str(s))


def _dossier(d):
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
            rows.append('<tr><td class="mono yes">%s</td><td>%s</td><td><b>%s</b><div class="src mono">%s%s</div></td></tr>'
                        % (_e(cls), _e(CLASSES[cls]), _e(", ".join(ids)), _e(src), _e(more)))
        else:
            rows.append('<tr><td class="mono no">%s</td><td class="no">%s</td><td class="no">none found</td></tr>' % (_e(cls), _e(CLASSES[cls])))

    if d["findings"]:
        fnd = "".join(
            '<div class="finding" style="border-color:%s"><div class="rule mono" style="color:%s">%s · %s</div>'
            '<p>%s</p><p class="fix"><b>Need-to-know fix:</b> %s</p><p class="ev mono">Evidence: %s</p></div>'
            % (SEV[f["severity"]], SEV[f["severity"]], _e(f["rule"]), _e(f["severity"].upper()),
               _e(f["why"]), _e(f["fix"]), _e(f["evidence"]))
            for f in d["findings"])
    else:
        fnd = '<p class="clean">No dangerous combinations found. Routine access only.</p>'

    n_high = sum(f["severity"] == "high" for f in d["findings"])
    return """
<section class="file">
  <div class="stamp mono" style="color:{c};border-color:{c}">{lvl}</div>
  <div class="meta mono">PERSONNEL FILE · AI AGENT</div>
  <h2>{name}</h2>
  <div class="meta mono">{path}</div>
  <p class="need">Clearance this agent would need: <b style="color:{c}">{lvl}</b> · {nf} finding(s), {nh} high</p>
  <h3>Powers on file</h3>
  <table><tr><th>Class</th><th>Meaning</th><th>Granted by</th></tr>{rows}</table>
  <h3>Vetting findings</h3>
  {fnd}
  <div class="receipt mono">Privacy receipt: vetted locally from {nfiles} file(s) ({files}). Nothing was executed or sent anywhere.</div>
</section>""".format(c=color, lvl=_e(d["clearance"]), name=_e(d["agent"]), path=_e(d["path"]),
                     nf=len(d["findings"]), nh=n_high, rows="".join(rows), fnd=fnd,
                     nfiles=len(d["files_read"]), files=_e(", ".join(d["files_read"]) or "none"))


def render_html(dossiers):
    now = datetime.datetime.now().strftime("%d %b %Y %H:%M")
    body = "".join(_dossier(d) for d in dossiers)
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Double-O Trust: vetting report</title><style>{css}</style></head>
<body><main>
<header class="top"><h1 class="mono">CLEARANCE</h1><p class="mono">Positive vetting for AI agents · {now}</p></header>
{body}
<footer>Clearance levels follow the UK Government Security Classifications (OFFICIAL, SECRET, TOP SECRET): the level shown is the clearance the agent would need for the powers it holds.
"Lethal trifecta" after Simon Willison. Built at SpyHack 2026 for the NCSC research problem book, AI in cyber security chapter.</footer>
</main></body></html>""".format(css=CSS, now=_e(now), body=body)


DEC = {"allow": "#3d6b4f", "refuse": "#b3261e"}


def render_ledger(entries, ok, bad, title="Crossing ledger"):
    """The checkpoint's ledger as a one-page border log."""
    rows = []
    for e in entries:
        if e.get("event") == "crossing":
            d = e.get("decision", "")
            who = " (human asked)" if e.get("asked_human") else ""
            rows.append('<tr><td class="mono">%s</td><td class="mono"><b>%s</b></td><td class="mono">%s / %s</td>'
                        '<td class="mono" style="color:%s;font-weight:700">%s%s</td><td>%s<div class="src mono">%s</div></td></tr>'
                        % (e["n"], _e(e.get("tool")), _e(e.get("needs")), _e(e.get("granted")), DEC.get(d, "#5f6368"),
                           _e(d.upper()), _e(who), _e(e.get("why")), _e(json.dumps(e.get("args", {}))[:160])))
        else:
            rows.append('<tr><td class="mono">%s</td><td colspan="4" class="src mono">read %s%s</td></tr>'
                        % (e["n"], _e(e.get("source")), " (untrusted)" if e.get("untrusted") else ""))
    status = ('<p class="clean">Hash chain intact: %d entries, none edited, removed or reordered.</p>' % len(entries) if ok else
              '<p style="color:#b3261e;font-weight:700">TAMPERING DETECTED at entry %s: the log was changed after it was written.</p>' % bad)
    body = """<section class="file"><div class="meta mono">CHECKPOINT CHARLIE · BORDER LOG</div><h2>%s</h2>%s
<table><tr><th>#</th><th>Tool</th><th>Needs / holds</th><th>Decision</th><th>Why · arguments (secrets redacted)</th></tr>%s</table>
<div class="receipt mono">Each entry carries the SHA-256 of the one before it, so changing any past crossing breaks every hash after it.</div></section>""" % (
        _e(title), status, "".join(rows))
    return """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Double-O Trust: crossing ledger</title><style>%s</style></head><body><main>
<header class="top"><h1 class="mono">CLEARANCE</h1><p class="mono">Checkpoint Charlie ledger</p></header>%s</main></body></html>""" % (CSS, body)
