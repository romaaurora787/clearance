#!/usr/bin/env python3
"""Build tinker/index.html (two-page A4 intelligence briefing) from out/results.json + the USGS CSVs.

Run after analysis.py:   python analysis.py && python build_brief.py
Charts are inline SVG; no external requests.
"""
import csv, json, math
from datetime import datetime
from pathlib import Path
from html import escape

HERE = Path(__file__).parent
R = json.loads((HERE / "out" / "results.json").read_text())
T = R["tests"]
INK, MUTE, RULE, ACC, SLATE, LIGHT = "#16181d", "#5a6070", "#c9ccd3", "#8b1e1e", "#2f4a66", "#b9c7d6"
DATES = {"2006": 2006.77, "2009": 2009.40, "2013": 2013.12, "2016a": 2016.02, "2016b": 2016.69, "2017": 2017.67}

# ---------- independent check: trend + jump using Lu et al. 2024 yields only ----------
lu = [t["published"]["Lu et al. 2024, Lg-wave spectra"][0] for t in T]
xs = [DATES[t["label"]] for t in T]
def fit(x, y):
    n = len(x); mx = sum(x) / n; my = sum(y) / n
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sum((a - mx) ** 2 for a in x)
    return b, my - b * mx
b_lu, a_lu = fit(xs[:5], [math.log10(v) for v in lu[:5]])
lu_pred = 10 ** (a_lu + b_lu * xs[5]); lu_jump = lu[5] / lu_pred
b_us, a_us = fit(xs[:5], [math.log10(t["preferred_kt"]) for t in T[:5]])
G = R["growth"]
assert abs(10 ** (a_us + b_us * xs[5]) - G["trend_prediction_2017_kt"]) / G["trend_prediction_2017_kt"] < 0.05  # matches analysis.py

# ---------- Cold War yardstick: catalogued explosion magnitudes (mb only) ----------
def site(r):
    p = r["place"]; lat = float(r["latitude"]); lon = float(r["longitude"])
    if "NV" in p or "Nevada" in p: return "Nevada (US)"
    if "Kurchatov" in p or (49 < lat < 51 and 77 < lon < 80): return "Semipalatinsk (USSR)"
    if "Novaya Zemlya" in p: return "Novaya Zemlya (USSR)"
    if "Russia" in p or "Kazakhstan" in p: return "Other USSR sites"
    if "Polynesia" in p: return "Mururoa (France)"
    if "China" in p: return "Lop Nur (China)"
    if "India" in p: return "Pokhran (India, 1974)"
    return None
rows = [r for r in csv.DictReader(open(HERE / "data" / "usgs_nuclear_explosions.csv", encoding="utf-8"))
        if r["magType"] == "mb" and r["mag"] and "Korea" not in r["place"] and r["time"][:4] <= "1998"]
SITES = ["Nevada (US)", "Semipalatinsk (USSR)", "Novaya Zemlya (USSR)", "Other USSR sites",
         "Mururoa (France)", "Lop Nur (China)", "Pokhran (India, 1974)"]
by = {s: [] for s in SITES}
for r in rows:
    s = site(r)
    if s: by[s].append(float(r["mag"]))
cw = [m for s in SITES for m in by[s]]
cw_n, cw_ge = len(cw), sum(m >= 6.3 for m in cw)
cw_years = sorted(r["time"][:4] for r in rows if site(r))
semi_max = max(by["Semipalatinsk (USSR)"])

# ---------- SVG helpers ----------
def txt(x, y, s, size=9, anchor="start", weight=400, fill=INK, italic=False):
    st = ' font-style="italic"' if italic else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}"{st}>{escape(s)}</text>'

# Fig 1: yields on log scale
def fig_yields():
    W, H, L, Rr, Tp, B = 1000, 325, 62, 940, 14, 290
    x0, x1 = 2005.7, 2018.3; ly0, ly1 = math.log10(0.3), math.log10(1500)
    X = lambda yr: L + (yr - x0) / (x1 - x0) * (Rr - L)
    Y = lambda kt: B - (math.log10(kt) - ly0) / (ly1 - ly0) * (B - Tp)
    o = [f'<svg class="fig" viewBox="0 0 {W} {H}" role="img" aria-labelledby="f1t"><title id="f1t">Yield of each North Korean nuclear test, log scale, 2006 to 2017, with 90% ranges, the independent Lu 2024 estimates and the 2006 to 2016 trend.</title><g font-family="Arial, Helvetica, sans-serif">']
    for kt, lab in [(1, "1 kt"), (10, "10 kt"), (100, "100 kt"), (1000, "1,000 kt")]:
        o.append(f'<line x1="{L}" x2="{Rr}" y1="{Y(kt):.1f}" y2="{Y(kt):.1f}" stroke="{RULE}" stroke-width=".7"/>')
        o.append(txt(L - 6, Y(kt) + 3, lab, 9, "end", fill=MUTE))
    for yr in range(2006, 2019, 2):
        o.append(txt(X(yr), B + 16, str(yr), 9, "middle", fill=MUTE))
    o.append(f'<line x1="{L}" x2="{Rr}" y1="{B}" y2="{B}" stroke="{INK}" stroke-width="1"/>')
    # Hiroshima reference
    o.append(f'<line x1="{L}" x2="{Rr}" y1="{Y(15):.1f}" y2="{Y(15):.1f}" stroke="{MUTE}" stroke-width=".8" stroke-dasharray="2 3"/>')
    o.append(txt(L + 4, Y(15) - 4, "Hiroshima, 15 kt", 8.5, fill=MUTE))
    # trend (our preferred estimates, first five tests)
    xa, xb = 2006.4, 2017.67
    o.append(f'<line x1="{X(xa):.1f}" y1="{Y(10**(a_us+b_us*xa)):.1f}" x2="{X(xb):.1f}" y2="{Y(10**(a_us+b_us*xb)):.1f}" stroke="{INK}" stroke-width="1" stroke-dasharray="5 3"/>')
    o.append(txt(X(2011.2), Y(10**(a_us+b_us*2011.2)) + 16, "2006–16 trend, doubling every ~3 yrs", 8.5, "middle", fill=INK))
    o.append(txt(X(xb) + 22, Y(10**(a_us+b_us*xb)) + 12, f"trend: {G['trend_prediction_2017_kt']:.0f} kt", 8.5, "start", 700, INK))
    # jump bracket
    yt, yo = Y(10**(a_us+b_us*xb)), Y(T[5]["preferred_kt"])
    o.append(f'<line x1="{X(xb)+16:.1f}" x2="{X(xb)+16:.1f}" y1="{yt:.1f}" y2="{yo+4:.1f}" stroke="{ACC}" stroke-width="1.4" marker-end="url(#ah)"/>')
    o.append(txt(X(xb) + 22, (yt + yo) / 2 + 3, f"×{G['jump_vs_trend']:.0f}", 13, "start", 700, ACC))
    o.append(f'<defs><marker id="ah" viewBox="0 0 8 8" refX="4" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L8 4 L0 8 z" fill="{ACC}"/></marker></defs>')
    for t, luv in zip(T, lu):
        x = X(DATES[t["label"]])
        o.append(f'<rect x="{x-5:.1f}" y="{Y(t["mc_p95_kt"]):.1f}" width="10" height="{Y(t["mc_p5_kt"])-Y(t["mc_p95_kt"]):.1f}" rx="2" fill="{LIGHT}"/>')
        o.append(f'<circle cx="{x:.1f}" cy="{Y(t["preferred_kt"]):.1f}" r="4.6" fill="{SLATE}"/>')
        xl, yl = x + 13, Y(luv)
        o.append(f'<path d="M{xl:.1f} {yl-4.5:.1f} L{xl+4.5:.1f} {yl:.1f} L{xl:.1f} {yl+4.5:.1f} L{xl-4.5:.1f} {yl:.1f} z" fill="{ACC}"/>')
    lab = {"2006": "1.5 kt", "2017": f"{T[5]['preferred_kt']:.0f} kt"}
    o.append(txt(X(DATES["2006"]) - 12, Y(T[0]["preferred_kt"]) + 3, "1.5 kt", 9, "end", 700, SLATE))
    o.append(txt(X(DATES["2017"]) - 10, Y(T[5]["preferred_kt"]) + 3, lab["2017"], 9, "end", 700, SLATE))
    o.append("</g></svg>")
    return "".join(o)

# Fig 2: one magnitude axis, two uses (Cold War yardstick + reading a 7th test)
def fig_scale():
    W, L, Rr = 1000, 200, 960
    m0, m1 = 3.5, 7.0
    X = lambda m: L + (m - m0) / (m1 - m0) * (Rr - L)
    rows_cw = SITES + ["Punggye-ri (DPRK), 6 tests"]
    rh = 17; top = 16
    sc = R["seventh_test_scenarios"]
    y_sc0 = top + len(rows_cw) * rh + 24
    H = y_sc0 + len(sc) * rh + 30
    o = [f'<svg class="fig" viewBox="0 0 {W} {H}" role="img" aria-labelledby="f2t"><title id="f2t">Body-wave magnitudes of catalogued Cold War nuclear explosions by test site, North Korea\'s six tests, and the magnitude a seventh test of each type would register.</title><g font-family="Arial, Helvetica, sans-serif">']
    for m in [3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0]:
        o.append(f'<line x1="{X(m):.1f}" x2="{X(m):.1f}" y1="{top-8}" y2="{H-22}" stroke="{RULE}" stroke-width=".6"/>')
        o.append(txt(X(m), H - 8, f"mb {m:.1f}", 9, "middle", fill=MUTE))
    o.append(txt(8, top - 4, f"Catalogued explosions, {cw_years[0]}–{cw_years[-1]}", 9, weight=700, fill=MUTE))
    for i, s in enumerate(rows_cw):
        y = top + 8 + i * rh
        dprk = s.startswith("Punggye")
        o.append(txt(L - 8, y + 3, s, 9, "end", 700 if dprk else 400, ACC if dprk else INK))
        vals = [t["mb"] for t in T] if dprk else by[s]
        for j, m in enumerate(vals):
            jy = ((j * 37) % 9 - 4) if not dprk else 0
            if dprk:
                o.append(f'<circle cx="{X(m):.1f}" cy="{y:.1f}" r="4.2" fill="{ACC}" stroke="#fff" stroke-width=".8"/>')
            else:
                o.append(f'<circle cx="{X(m):.1f}" cy="{y+jy*0.9:.1f}" r="2.3" fill="{SLATE}" fill-opacity=".35"/>')
        if not dprk:
            o.append(txt(Rr + 4, y + 3, f"n={len(vals)}", 8, fill=MUTE))
    # 2017 marker line through Cold War block
    x63 = X(6.3)
    o.append(f'<line x1="{x63:.1f}" x2="{x63:.1f}" y1="{top-8}" y2="{top + len(rows_cw)*rh + 2}" stroke="{ACC}" stroke-width="1.1" stroke-dasharray="3 2"/>')
    o.append(txt(x63 + 4, top - 1, "2017 test, mb 6.3", 9, weight=700, fill=ACC))
    # 7th-test block
    o.append(f'<line x1="8" x2="{Rr}" y1="{y_sc0-16}" y2="{y_sc0-16}" stroke="{INK}" stroke-width=".8"/>')
    o.append(txt(8, y_sc0 - 4, "If a 7th test registers…", 9, weight=700, fill=MUTE))
    for i, s in enumerate(sc):
        y = y_sc0 + 8 + i * rh
        lo, hi = s["mb_range"]
        if hi - lo < 0.06: lo, hi = lo - 0.03, hi + 0.03
        o.append(txt(L - 8, y + 3, f"{s['scenario']}, {s['kt']:g} kt", 9, "end"))
        o.append(f'<rect x="{X(lo):.1f}" y="{y-5}" width="{X(hi)-X(lo):.1f}" height="10" rx="2" fill="{LIGHT}"/>')
        o.append(f'<circle cx="{X(s["mb_preferred"]):.1f}" cy="{y}" r="3.6" fill="{SLATE}"/>')
        o.append(txt(X(hi) + 8, y + 3, f"mb {s['mb_range'][0]:.1f}–{s['mb_range'][1]:.1f}", 8.5, fill=MUTE))
    o.append("</g></svg>")
    return "".join(o)

# Fig 3: gaps between tests
def fig_gaps():
    labels = ["2006→09", "2009→13", "2013→Jan 16", "Jan→Sep 16", "2016→17", "2017→today"]
    vals = R["gaps_years"] + [R["years_since_last_test"]]
    W, L, Rr, rh = 470, 92, 430, 15
    H = len(vals) * rh + 22
    X = lambda v: L + v / 10 * (Rr - L)
    o = [f'<svg class="fig" viewBox="0 0 {W} {H}" role="img" aria-labelledby="f3t"><title id="f3t">Years between North Korean nuclear tests. The current gap since September 2017 is 9.3 years, the longest.</title><g font-family="Arial, Helvetica, sans-serif">']
    for v in [0, 2, 4, 6, 8, 10]:
        o.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="2" y2="{H-16}" stroke="{RULE}" stroke-width=".6"/>')
        o.append(txt(X(v), H - 4, f"{v} yr", 8.5, "middle", fill=MUTE))
    for i, (lab, v) in enumerate(zip(labels, vals)):
        y = 6 + i * rh; last = i == len(vals) - 1
        o.append(txt(L - 6, y + 8, lab, 8.8, "end", 700 if last else 400, ACC if last else INK))
        o.append(f'<rect x="{L}" y="{y}" width="{X(v)-L:.1f}" height="10" rx="2" fill="{ACC if last else LIGHT}"/>')
        o.append(txt(X(v) - 4, y + 8.5, f"{v:.1f} and counting", 8.5, "end", 700, "#fff") if last else txt(X(v) + 4, y + 8.5, f"{v:.1f}", 8.5, fill=MUTE))
    o.append("</g></svg>")
    return "".join(o)

t17 = T[5]
html = (HERE / "template.html").read_text(encoding="utf-8")
vals = {
    "FIG_YIELDS": fig_yields(), "FIG_SCALE": fig_scale(), "FIG_GAPS": fig_gaps(),
    "Y17": f"{t17['preferred_kt']:.0f}", "Y17_P5": f"{t17['mc_p5_kt']:.0f}", "Y17_P95": f"{t17['mc_p95_kt']:.0f}",
    "Y17_MED": f"{t17['mc_median_kt']:.0f}", "HIRO": f"{t17['hiroshimas']:.0f}",
    "JUMP": f"{G['jump_vs_trend']:.0f}", "TREND": f"{G['trend_prediction_2017_kt']:.0f}", "DBL": f"{G['doubling_years_first5']:.0f}",
    "LU_JUMP": f"{lu_jump:.0f}", "LU_PRED": f"{lu_pred:.0f}",
    "GAP": f"{R['years_since_last_test']:.1f}", "GAPX": f"{R['years_since_last_test']/max(R['gaps_years']):.1f}",
    "CW_N": str(cw_n), "CW_GE": str(cw_ge), "SEMI_MAX": f"{semi_max:.1f}",
    "CW_Y0": cw_years[0], "CW_Y1": cw_years[-1],
}
for k, v in vals.items():
    html = html.replace("{{" + k + "}}", v)
assert "{{" not in html, "unfilled placeholder"
(HERE / "index.html").write_text(html, encoding="utf-8")
print({k: v for k, v in vals.items() if not k.startswith("FIG")})
