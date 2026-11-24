"""Run the pre-registered tests (analysis/hypotheses.json -> decision_rules) and score hypotheses.

Usage: uv run python analysis/run_tests.py
Writes analysis/results.json and prints a summary.
"""
import csv, json, math
from datetime import date
from pathlib import Path

import numpy as np
from scipy import stats
from shapely.geometry import shape

RNG = np.random.default_rng(20261123)
N_PERM = 10_000
HYP = json.load(open("analysis/hypotheses.json"))
LIT = {  # literature-based observations (half weight), see decision_rules T11_T12_T13
    "T11_markings": ("-", "No inscriptions, numerals or scale marks on any known example (Guggenberger 1999, 2001)."),
    "T12_wear": ("-", "Many drilled hole rims look unused, 'as new' (Guggenberger 1999); no systematic wear study exists."),
    "T13_residue": (None, "Only one report (wax inside Feldberg, c. 1900), considered doubtful (Guggenberger 1999). Inconclusive."),
}


def load_objects():
    rows = list(csv.DictReader(open("data/catalogue/dodecahedra.csv")))
    for r in rows:
        for k in ("lat", "lon", "date_from", "date_to", "height_mm", "width_mm", "weight_g"):
            r[k] = float(r[k]) if r[k] not in ("", None) else None
        r["hole_diameters_mm"] = json.loads(r["hole_diameters_mm"] or "[]")
    return rows


def to_xy(lat, lon):
    """Equirectangular km around 49N, adequate for distances < ~200 km."""
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    return np.c_[lon * 111.32 * math.cos(math.radians(49)), lat * 110.57]


def haversine_min(lat, lon, plat, plon):
    """Distance (km) from each point to the nearest of a set of points."""
    la, lo = np.radians(lat)[:, None], np.radians(lon)[:, None]
    pa, po = np.radians(plat)[None, :], np.radians(plon)[None, :]
    a = np.sin((pa - la) / 2) ** 2 + np.cos(la) * np.cos(pa) * np.sin((po - lo) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a)).min(axis=1)


def perm_test(find_vals, base_vals, stat):
    """Two-sided permutation-style test: compare stat(finds) with stat of random baseline samples of equal size."""
    obs, n = stat(find_vals), len(find_vals)
    sims = np.array([stat(RNG.choice(base_vals, n, replace=False)) for _ in range(N_PERM)])
    lo, hi = (sims <= obs).mean(), (sims >= obs).mean()
    return obs, float(np.mean(sims)), float(min(1.0, 2 * min(lo, hi)))


def main():
    objs = load_objects()
    sites = json.load(open("data/layers/roman_sites.geojson"))["features"]
    s_lat = np.array([f["geometry"]["coordinates"][1] for f in sites])
    s_lon = np.array([f["geometry"]["coordinates"][0] for f in sites])
    s_cls = np.array([f["properties"]["class"] for f in sites])

    located = [o for o in objs if o["coord_precision"] in ("exact", "site", "town")]
    f_lat = np.array([o["lat"] for o in located]); f_lon = np.array([o["lon"] for o in located])
    # baseline: Roman sites within 100 km of any find
    near = haversine_min(s_lat, s_lon, f_lat, f_lon) <= 100
    b_lat, b_lon, b_cls = s_lat[near], s_lon[near], s_cls[near]
    tests = {}

    def share_within(cls, label, key):
        m = s_cls == cls
        d_f = haversine_min(f_lat, f_lon, s_lat[m], s_lon[m])
        d_b = haversine_min(b_lat, b_lon, s_lat[m], s_lon[m])
        out = {}
        for r in (5, 10):
            obs, exp, p = perm_test((d_f <= r).astype(float), (d_b <= r).astype(float), np.mean)
            out[r] = (obs, exp, p)
        obs, exp, p = out[5]
        eff = "+" if (p < 0.05 and obs > exp) else "-" if (p < 0.05 and obs < exp) else "0"
        tests[key] = {"status": "tested", "effect": eff, "n": len(located), "p": round(p, 4),
                      "observed": f"{obs:.0%} of finds within 5 km of {label} vs {exp:.0%} of Roman sites (p={p:.3f}); "
                                  f"10 km: {out[10][0]:.0%} vs {out[10][1]:.0%} (p={out[10][2]:.3f})"}

    share_within("military", "a fort", "T1_military")
    share_within("sanctuary", "a sanctuary", "T2_sanctuary")
    share_within("town", "a town", "T4_urban")

    # T3 roads
    roads = [shape(f["geometry"]) for f in json.load(open("data/layers/roads.geojson"))["features"]]
    pts = []
    for g in roads:
        for part in getattr(g, "geoms", [g]):
            c = np.asarray(part.coords)
            # densify every ~1 km so point-to-vertex distance approximates point-to-line
            for (x0, y0), (x1, y1) in zip(c[:-1], c[1:]):
                k = max(1, int(math.hypot((x1 - x0) * 73, (y1 - y0) * 111)))
                t = np.linspace(0, 1, k, endpoint=False)
                pts.append(np.c_[y0 + (y1 - y0) * t, x0 + (x1 - x0) * t])
    rp = np.vstack(pts)
    from scipy.spatial import cKDTree
    tree = cKDTree(to_xy(rp[:, 0], rp[:, 1]))
    d_f = tree.query(to_xy(f_lat, f_lon))[0]; d_b = tree.query(to_xy(b_lat, b_lon))[0]
    obs, exp, p = perm_test(d_f, d_b, np.median)
    eff = "+" if (p < 0.05 and obs < exp) else "-" if (p < 0.05 and obs > exp) else "0"
    tests["T3_roads"] = {"status": "tested", "effect": eff, "n": len(located), "p": round(p, 4),
                         "observed": f"median {obs:.1f} km to a known road vs {exp:.1f} km for Roman sites (p={p:.3f})"}

    # T5 context
    known = [o["find_context"] for o in objs if o["find_context"] not in ("unknown", "stray_detector")]
    ritual = sum(c in ("grave", "hoard", "sanctuary_temple") for c in known)
    if len(known) >= 15:
        sh = ritual / len(known)
        eff = "ritual" if sh >= 0.25 else "practical" if sh <= 0.10 else "mixed"
        mix = ", ".join(f"{c} {known.count(c)}" for c in sorted(set(known), key=lambda c: -known.count(c)))
        tests["T5_context"] = {"status": "tested", "effect": eff, "n": len(known),
                               "observed": f"{eff}: {ritual}/{len(known)} known contexts are graves, hoards or sanctuaries ({sh:.0%}). {mix}"}
    else:
        tests["T5_context"] = {"status": "insufficient", "n": len(known), "observed": f"only {len(known)} known contexts"}

    # T6 latitude
    holed = [o for o in objs if len(o["hole_diameters_mm"]) >= 10 and o["lat"] is not None and o["coord_precision"] != "none"]
    if len(holed) >= 8:
        lat = np.array([o["lat"] for o in holed])
        ratio = np.array([max(o["hole_diameters_mm"]) / min(o["hole_diameters_mm"]) for o in holed])
        rel = [(o, np.mean(o["hole_diameters_mm"]) / (o["height_mm"] or o["width_mm"])) for o in holed if (o["height_mm"] or o["width_mm"])]
        r1, p1 = stats.spearmanr(lat, ratio)
        r2, p2 = stats.spearmanr([o["lat"] for o, _ in rel], [v for _, v in rel]) if len(rel) >= 8 else (float("nan"), 1.0)
        eff = "+" if min(p1, p2) < 0.025 else "-"
        slope, icpt = np.polyfit(lat, ratio, 1)
        robust = []
        for cc in sorted({o["country"] for o in holed}):
            keep = [i for i, o in enumerate(holed) if o["country"] != cc]
            if len(keep) >= 8:
                rr, pp = stats.spearmanr(lat[keep], ratio[keep]); robust.append(f"without {cc}: ρ={rr:.2f} p={pp:.3f}")
        cells = {}
        for o, v in zip(holed, ratio):
            cells.setdefault((round(o["lat"] * 2) / 2, round(o["lon"] * 2) / 2), []).append(v)
        if len(cells) >= 8:
            rr, pp = stats.spearmanr([k[0] for k in cells], [np.mean(v) for v in cells.values()])
            robust.append(f"averaged per 0.5° cell (n={len(cells)}): ρ={rr:.2f} p={pp:.3f}")
        tests["T6_latitude"] = {"status": "tested", "effect": eff, "n": len(holed), "robustness": robust,
            "observed": f"{'pattern' if eff == '+' else 'no pattern'}: Spearman ρ={r1:.2f} (p={p1:.3f}) for hole ratio, ρ={r2:.2f} (p={p2:.3f}) for mean hole/height, n={len(holed)}",
            "chart": {"title": "Largest ÷ smallest hole vs latitude", "x_label": "latitude °N", "y_label": "ratio",
                      "fit": {"a": float(icpt), "b": float(slope)},
                      "points": [{"uid": o["uid"], "x": round(o["lat"], 2), "y": round(float(v), 2), "label": o["name"]} for o, v in zip(holed, ratio)]}}
    else:
        tests["T6_latitude"] = {"status": "insufficient", "n": len(holed), "observed": f"only {len(holed)} objects with ≥10 measured holes"}

    # T7 units. Revised 2026-11-23 (see hypotheses.json 'revisions'): Kendall cosine quantogram
    # against a smoothed null, because the pre-registered Rayleigh test on (d/u mod 1) is invalid when
    # the diameters span only 1-3 cycles of u (any non-uniform size distribution gives non-uniform phases).
    holes = np.array([h for o in objs for h in o["hole_diameters_mm"]], float)
    if len(holes) >= 60:
        def phi(x, q):
            return math.sqrt(2 / len(x)) * np.cos(2 * np.pi * x / q).sum()
        res = []
        for u in (9.25, 18.5, 12.3, 24.6):
            obs = phi(holes, u)
            # null: same size distribution smoothed at the scale of the unit (Gaussian kernel, sd = u/2),
            # which erases any lumpiness at multiples of u but keeps the overall shape
            sims = np.array([phi(np.abs(RNG.choice(holes, len(holes)) + RNG.normal(0, u / 2, len(holes))), u) for _ in range(2000)])
            res.append((u, obs, float((sims >= obs).mean())))
        # Not scored: see revision 2 in hypotheses.json. Holes span only ~1-3 units, so any test of
        # clustering at multiples of u is confounded with the overall (unimodal, mode ~14 mm) size distribution.
        tests["T7_units"] = {"status": "inconclusive", "effect": None, "n": int(len(holes)),
            "observed": f"Cannot be tested: {len(holes)} holes from {sum(1 for o in objs if o['hole_diameters_mm'])} objects span only 1–3 units, so 'clustered at a unit' and "
                        "'most holes are ~14 mm' look the same. Quantogram p-values for reference: "
                        + ", ".join(f"{u} mm p={pv:.3f}" for u, _, pv in res)
                        + ". Guggenberger (1999) found no repeated calibres between objects."}
    else:
        tests["T7_units"] = {"status": "insufficient", "n": int(len(holes)), "observed": f"only {len(holes)} measured holes"}

    # T8 size spread
    hs = np.array([o["height_mm"] for o in objs if o["height_mm"]], float); which = "height"
    if len(hs) < 10:
        hs = np.array([o["width_mm"] for o in objs if o["width_mm"]], float); which = "width"
    if len(hs) >= 10:
        cv = hs.std(ddof=1) / hs.mean()
        eff = "-" if cv < 0.10 else "+" if cv > 0.25 else "0"
        tests["T8_size_spread"] = {"status": "tested", "effect": eff, "n": len(hs),
            "observed": f"{which} {hs.min():.0f}–{hs.max():.0f} mm, CV={cv:.2f} ({'loose' if eff == '+' else 'tight' if eff == '-' else 'moderate'})"}
    else:
        tests["T8_size_spread"] = {"status": "insufficient", "n": len(hs), "observed": "too few measured objects"}

    # T9 extent
    loc = [o for o in objs if o["lat"] is not None]
    inside = sum(o["lat"] > 43 and o["lon"] < 21 for o in loc)
    sh = inside / len(loc)
    eff = "nw" if sh >= 0.9 else "empire" if sh < 0.7 else "mixed"
    outside = [o["name"] for o in loc if not (o["lat"] > 43 and o["lon"] < 21)]
    tests["T9_extent"] = {"status": "tested", "effect": eff, "n": len(loc),
        "observed": f"{sh:.0%} of located finds in the north-western provinces" + (f"; outside: {', '.join(outside)}" if outside else "")}

    # T10 date (aoristic)
    dated = [o for o in objs if o["date_from"] is not None and o["date_kind"] == "context"]
    if len(dated) >= 8:
        yrs = np.arange(100, 451)
        mass = np.zeros_like(yrs, float)
        for o in dated:
            m = (yrs >= o["date_from"]) & (yrs <= o["date_to"])
            if m.any():
                mass[m] += 1 / m.sum()
        crisis = mass[(yrs >= 235) & (yrs <= 285)].sum() / mass.sum()
        eff = "crisis" if crisis >= 0.40 else "flat"
        tests["T10_date"] = {"status": "tested", "effect": eff, "n": len(dated),
            "observed": f"{crisis:.0%} of dated probability mass falls in AD 235–285 (uniform 150–400 would give 20%)",
            "chart": {"title": "Dated finds: probability mass per decade", "x_label": "AD", "y_label": "finds",
                      "points": [{"uid": "", "x": int(d), "y": round(float(mass[(yrs >= d) & (yrs < d + 10)].sum()), 2), "label": f"{d}s"} for d in range(100, 450, 10)]}}
    else:
        tests["T10_date"] = {"status": "insufficient", "n": len(dated), "observed": f"only {len(dated)} finds with a dated Roman context"}

    for k, (eff, txt) in LIT.items():
        tests[k] = {"status": "literature" if eff else "inconclusive", "effect": eff, "observed": txt}

    # scoring
    hyps = []
    for h in HYP["hypotheses"]:
        score, hard_conf, matches = 0.0, 0, []
        for t, pred in h["predictions"].items():
            r = tests.get(t, {})
            if pred == "0" or r.get("status") not in ("tested", "literature") or r.get("effect") in (None, "0"):
                matches.append({"test": t, "predicted": pred, "agree": None}); continue
            w = 0.5 if r["status"] == "literature" else 1.0
            agree = pred == r["effect"]
            score += w if agree else -w
            hard_conf += (not agree) and w == 1.0
            matches.append({"test": t, "predicted": pred, "agree": agree})
        verdict = "consistent" if score >= 1 and hard_conf == 0 else "contradicted" if score <= -1 or hard_conf >= 2 else "mixed"
        hyps.append({"id": h["id"], "name": h["name"], "score": round(score, 1), "verdict": verdict, "matches": matches})

    out = {"generated": date.today().isoformat(), "n_objects": len(objs), "n_located": len(located),
           "n_baseline_sites": int(near.sum()), "tests": tests, "hypotheses": hyps}
    Path("analysis/results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(f"objects {len(objs)}, located (town or better) {len(located)}, baseline sites {near.sum()}")
    for k, v in tests.items():
        print(f"{k:16} {v['status']:12} {str(v.get('effect')):8} {v['observed']}")
        for line in v.get("robustness", []):
            print(f"{'':38}robustness: {line}")
    print()
    for h in sorted(hyps, key=lambda h: -h["score"]):
        print(f"{h['score']:+5.1f}  {h['verdict']:12} {h['id']} {h['name']}")


if __name__ == "__main__":
    main()
