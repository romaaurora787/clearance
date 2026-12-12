#!/usr/bin/env python3
"""How big were North Korea's nuclear tests? Yield estimates from public earthquake data.

Inputs : data/usgs_punggye_ri.csv  (USGS ComCat, all events M>=2 at the test site, 2006 -> 12 Dec 2026)
Outputs: out/results.json (everything the briefing and charts need), printed summary.

Method
  Underground explosions register as earthquakes. Their body-wave magnitude (mb) grows with the
  logarithm of explosive yield:  mb = A + B * log10(yield_kt).  A and B depend on the rock and the
  site, and North Korea's site was never calibrated with known yields, so we use three relations:
    * Voytan et al. 2019 (JGR)      mb = 4.13 + 0.90 log10 Y   calibrated FOR this site (preferred)
    * Bowers et al. 2001            mb = 4.25 + 0.75 log10 Y   hard rock, Novaya Zemlya (Soviet site)
    * Ringdal et al. 1992           mb = 4.45 + 0.75 log10 Y   Semipalatinsk (Soviet site, Kazakhstan)
  Uncertainty: Monte Carlo over magnitude error (sd 0.1, since USGS and CTBTO differ by about 0.2)
  and over the choice of relation (preferred relation weighted 50%, others 25% each).
"""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)

RELATIONS = {  # name: (A, B, weight, source)
    "Voytan 2019 (site-calibrated)": (4.13, 0.90, 0.50, "Voytan, Lay, Chaves & Ohman, JGR Solid Earth 2019, doi:10.1029/2019JB017418"),
    "Bowers 2001 (Novaya Zemlya hard rock)": (4.25, 0.75, 0.25, "Bowers et al. 2001, as used by Gaebler et al., Solid Earth 2019"),
    "Ringdal 1992 (Semipalatinsk)": (4.45, 0.75, 0.25, "Ringdal, Marshall & Alewine 1992, GJI"),
}
HIROSHIMA_KT, NAGASAKI_KT = 15.0, 21.0

# Independent published estimates, for cross-checking (kt): (central, low, high)
PUBLISHED = {
    "Voytan 2019, P-wave modelling": {2006: (2.6, 1.4, 4.5), 2009: (6.8, 4.4, 9.8), 2013: (16.1, 8.6, 27.6),
                                       "2016a": (11.9, 6.9, 19.0), "2016b": (18.8, 12.8, 27.1), 2017: (230, 180, 280)},
    "Lu et al. 2024, Lg-wave spectra": {2006: (4.6,) * 3, 2009: (8.5,) * 3, 2013: (19.9,) * 3,
                                        "2016a": (20.9,) * 3, "2016b": (24.7,) * 3, 2017: (337.4,) * 3},
}
LABELS = {"2006-10-09": 2006, "2009-05-25": 2009, "2013-02-12": 2013, "2016-01-06": "2016a",
          "2016-09-09": "2016b", "2017-09-03": 2017}


def yield_kt(mb, a, b):
    return 10 ** ((mb - a) / b)


def mb_for(y_kt, a, b):
    return a + b * np.log10(y_kt)


def load():
    rows = list(csv.DictReader(open(HERE / "data" / "usgs_punggye_ri.csv")))
    for r in rows:
        r["t"] = datetime.fromisoformat(r["time"].replace("Z", "+00:00"))
        r["mag"] = float(r["mag"])
    rows.sort(key=lambda r: r["t"])
    tests = [r for r in rows if r["magType"] == "mb" and r["mag"] >= 4.2 and str(r["t"].date()) in LABELS]
    after = [r for r in rows if r not in tests]
    return tests, after


def main():
    rng = np.random.default_rng(42)
    tests, after = load()
    names = list(RELATIONS)
    weights = np.array([RELATIONS[n][2] for n in names])
    n = 200_000
    results = []
    for r in tests:
        mb = r["mag"]
        per_rel = {nm: yield_kt(mb, *RELATIONS[nm][:2]) for nm in names}
        pick = rng.choice(len(names), size=n, p=weights)
        a = np.array([RELATIONS[nm][0] for nm in names])[pick]
        b = np.array([RELATIONS[nm][1] for nm in names])[pick]
        sims = yield_kt(mb + rng.normal(0, 0.1, n), a, b)
        lo, med, hi = np.percentile(sims, [5, 50, 95])
        label = LABELS[str(r["t"].date())]
        results.append({
            "label": str(label), "date": str(r["t"].date()), "mb": mb,
            "preferred_kt": round(per_rel[names[0]], 1),
            "by_relation_kt": {k: round(v, 1) for k, v in per_rel.items()},
            "mc_median_kt": round(float(med), 1), "mc_p5_kt": round(float(lo), 1), "mc_p95_kt": round(float(hi), 1),
            "hiroshimas": round(per_rel[names[0]] / HIROSHIMA_KT, 1),
            "published": {src: list(v[label]) for src, v in PUBLISHED.items()},
        })

    # Growth: trend through the first five (fission-era) tests vs the 2017 jump
    t0 = tests[0]["t"]
    yrs = np.array([(r["t"] - t0).days / 365.25 for r in tests])
    logy = np.log10([x["preferred_kt"] for x in results])
    slope, icpt = np.polyfit(yrs[:5], logy[:5], 1)
    trend_2017 = 10 ** (icpt + slope * yrs[5])
    doubling_years_first5 = np.log10(2) / slope
    overall_factor = results[-1]["preferred_kt"] / results[0]["preferred_kt"]
    doubling_years_all = (yrs[5] - yrs[0]) / np.log2(overall_factor)

    # Gaps between tests, and since the last one
    today = datetime(2026, 12, 12, tzinfo=tests[-1]["t"].tzinfo)
    gaps = [round((tests[i + 1]["t"] - tests[i]["t"]).days / 365.25, 2) for i in range(len(tests) - 1)]
    since_last = round((today - tests[-1]["t"]).days / 365.25, 2)

    # What a 7th test would look like on a seismometer (preferred relation, +/- relation spread)
    scenarios = []
    for name, kt in [("Small tactical warhead", 5), ("Hiroshima-size", 15), ("Repeat of 2017", 250), ("Half-megaton", 500)]:
        mbs = [mb_for(kt, *RELATIONS[nm][:2]) for nm in names]
        scenarios.append({"scenario": name, "kt": kt, "mb_preferred": round(mbs[0], 1),
                          "mb_range": [round(min(mbs), 1), round(max(mbs), 1)]})

    aftershocks = [{"time": r["time"], "mag": r["mag"], "magType": r["magType"],
                    "minutes_after_2017": round((r["t"] - tests[-1]["t"]).total_seconds() / 60, 1)} for r in after]

    out = {
        "relations": {k: {"A": v[0], "B": v[1], "weight": v[2], "source": v[3]} for k, v in RELATIONS.items()},
        "tests": results,
        "growth": {"trend_slope_log10_per_year_first5": round(slope, 3),
                   "doubling_years_first5": round(doubling_years_first5, 2),
                   "doubling_years_2006_2017": round(doubling_years_all, 2),
                   "overall_factor_2006_2017": round(overall_factor, 0),
                   "trend_prediction_2017_kt": round(trend_2017, 1),
                   "jump_vs_trend": round(results[-1]["preferred_kt"] / trend_2017, 1)},
        "gaps_years": gaps, "years_since_last_test": since_last,
        "post_2017_events": aftershocks,
        "seventh_test_scenarios": scenarios,
        "reference": {"hiroshima_kt": HIROSHIMA_KT, "nagasaki_kt": NAGASAKI_KT},
        "data_source": "USGS ComCat FDSN query, box 40.9-41.6N 128.7-129.4E, M>=2, 2006-01-01 to 2026-12-12",
    }
    (OUT / "results.json").write_text(json.dumps(out, indent=2))

    print(f"{'test':6} {'mb':>4} {'preferred':>10} {'90% range':>16} {'xHiroshima':>11}   by relation")
    for x in results:
        rel = " / ".join(f"{v:g}" for v in x["by_relation_kt"].values())
        print(f"{x['label']:6} {x['mb']:4.1f} {x['preferred_kt']:8.1f}kt {x['mc_p5_kt']:6.1f}-{x['mc_p95_kt']:6.1f}kt {x['hiroshimas']:10.1f}x   {rel}")
    g = out["growth"]
    print(f"\nFirst five tests: yield doubled every {g['doubling_years_first5']} years. Trend predicted "
          f"{g['trend_prediction_2017_kt']} kt for 2017; observed ~{results[-1]['preferred_kt']} kt "
          f"= {g['jump_vs_trend']}x above trend.")
    print(f"2006->2017: x{g['overall_factor_2006_2017']:.0f} (doubling every {g['doubling_years_2006_2017']} yrs on average)")
    print(f"Gaps between tests (yrs): {gaps}; since last test: {since_last} yrs")
    print("Post-test events:", [(a['mag'], a['magType'], a['minutes_after_2017']) for a in aftershocks])
    print("7th-test signatures:", [(s['scenario'], s['kt'], s['mb_preferred'], s['mb_range']) for s in scenarios])


if __name__ == "__main__":
    main()
