"""Merge Guggenberger's list with the sourced per-object enrichment into one catalogue.

Usage: uv run python scripts/build_catalogue.py
Inputs : data/catalogue/guggenberger.csv, data/catalogue/enrichment/*.json (agent-researched, sourced),
         data/catalogue/nouwen/nouwen1993.json + crosswalk.csv (Nouwen 1993 catalogue, fills gaps;
         crosswalk context/date columns are curated readings of Nouwen's find circumstances)
Outputs: data/catalogue/dodecahedra.csv  (one row per object, all fields)
         data/catalogue/dodecahedra.geojson (objects with coordinates)
"""
import csv, json, re
from pathlib import Path

CAT = Path("data/catalogue")
CONTEXTS = {"settlement_town", "vicus", "military", "villa_rural", "grave", "hoard", "sanctuary_temple",
            "river_water", "bath", "workshop", "stray_detector", "unknown"}
PRECISION = {"exact", "site", "town", "region", "none"}
FIELDS = ["uid", "g_no", "name", "country", "place", "year_discovered", "type", "lat", "lon", "coord_precision",
          "coord_source", "ancient_site", "find_context", "context_notes", "date_from", "date_to", "date_basis",
          "date_kind", "height_mm", "width_mm", "weight_g", "hole_diameters_mm", "hole_pairs", "knob_count", "decoration", "condition", "condition_class", "possible_duplicate_of",
          "material_notes", "museum", "inventory_no", "pas_id", "image_url", "sources", "notes"]


def num(v):
    if v in (None, "", []):
        return None
    try:
        f = float(v)
        return int(f) if f.is_integer() else round(f, 2)
    except (TypeError, ValueError):
        return None


def clean(e, problems):
    tag = f"G{e.get('g_no')}" if e.get("g_no") else e.get("name")
    ctx = e.get("find_context") or "unknown"
    if ctx not in CONTEXTS:
        problems.append(f"{tag}: unknown find_context {ctx!r} -> unknown"); ctx = "unknown"
    prec = e.get("coord_precision") or "none"
    if prec not in PRECISION:
        problems.append(f"{tag}: bad coord_precision {prec!r}"); prec = "none"
    lat, lon = num(e.get("lat")), num(e.get("lon"))
    if prec == "none":
        lat = lon = None
    elif lat is None or lon is None or not (35 < lat < 60 and -12 < lon < 30):
        problems.append(f"{tag}: precision {prec} but coordinates {lat},{lon} missing/out of area -> none")
        prec, lat, lon = "none", None, None
    holes = [h for h in (num(x) for x in (e.get("hole_diameters_mm") or [])) if h is not None]
    df, dt = num(e.get("date_from")), num(e.get("date_to"))
    if (df is None) != (dt is None):
        df = dt = df if dt is None else dt
    if df is not None and not (-100 <= df <= dt <= 500):
        problems.append(f"{tag}: implausible date {df}-{dt} -> dropped"); df = dt = None
    if any(e.get(k) not in (None, "", []) for k in ("height_mm", "width_mm", "weight_g")) or holes or df is not None \
            or prec in ("exact", "site"):
        if not e.get("sources"):
            problems.append(f"{tag}: has facts but no sources")
    return {
        "lat": lat, "lon": lon, "coord_precision": prec, "coord_source": e.get("coord_source"),
        "ancient_site": e.get("ancient_site"), "find_context": ctx, "context_notes": e.get("context_notes"),
        "date_from": df, "date_to": dt, "date_basis": e.get("date_basis") if df is not None else None,
        "date_kind": None if df is None else "object" if OBJECT_DATE.search(e.get("date_basis") or "") else "context",
        "hole_pairs": [],
        "height_mm": num(e.get("height_mm")), "width_mm": num(e.get("width_mm")), "weight_g": num(e.get("weight_g")),
        "hole_diameters_mm": holes, "knob_count": num(e.get("knob_count")), "decoration": e.get("decoration"),
        "condition": e.get("condition"), "material_notes": e.get("material_notes"), "museum": e.get("museum"),
        "inventory_no": e.get("inventory_no"), "pas_id": e.get("pas_id"), "image_url": e.get("image_url"),
        "sources": list(e.get("sources") or []), "notes": e.get("notes"),
    }


NOUWEN_SRC = ("Nouwen 1993, De Romeinse pentagon-dodecaëder (catalogue no. {n}), as reproduced by J. Thiel: "
              "https://web.archive.org/web/20001119160000/http://www.cpu.lu:80/gka/ddkat.htm")
OBJECT_DATE = re.compile(r"object date|not a dated find context|\bPAS\b|wikidata|commons", re.I)


def apply_nouwen(row, n, xw, problems):
    """Fill gaps from Nouwen; apply curated crosswalk context/date."""
    if len(n["hole_diameters_mm"]) > len(row["hole_diameters_mm"]):
        row["hole_diameters_mm"] = n["hole_diameters_mm"]; row["hole_pairs"] = n["hole_pairs"]
    for k in ("width_mm", "height_mm", "weight_g", "decoration", "condition", "museum", "inventory_no"):
        if row.get(k) in (None, "") and n.get(k) not in (None, ""):
            row[k] = n[k]
    if n.get("find_circumstances"):
        row["context_notes"] = "; ".join(x for x in (row.get("context_notes"), f"Nouwen: {n['find_circumstances']}") if x)
    if xw["context"]:
        if row["find_context"] not in ("unknown", "stray_detector", xw["context"]):
            problems.append(f"{row['uid']}: context {row['find_context']} -> {xw['context']} (Nouwen find circumstances)")
        row["find_context"] = xw["context"]
    if xw["date_from"]:
        row["date_from"], row["date_to"] = int(xw["date_from"]), int(xw["date_to"])
        row["date_basis"], row["date_kind"] = xw["date_basis"], "context"
    row["sources"] = row["sources"] + [NOUWEN_SRC.format(n=n["n_no"])]


# Possible duplicates flagged in the literature (Greiner 1996; per-object research notes)
POSSIBLE_DUPLICATES = {"G59": "G71", "G71": "G59", "G72": "G73", "G73": "G72"}


def condition_class(text):
    """Normalise free-text condition (English or Nouwen's German) to complete/damaged/fragment."""
    t = (text or "").lower()
    if not t:
        return None
    if re.search(r"fragment|3/4|nur (noch|mehr|eine)|only .* (faces|sides)|half", t):
        return "fragment"
    if re.search(r"damag|beschädig|gebrochen|broken|missing|corrod|korrod|dent", t):
        return "damaged"
    if re.search(r"complete|intakt|^gut|intact|good", t):
        return "complete"
    return None


def main():
    base = {int(r["g_no"]): r for r in csv.DictReader(open(CAT / "guggenberger.csv"))}
    enrich, extra, problems = {}, [], []
    for p in sorted((CAT / "enrichment").glob("*.json")):
        for e in json.load(open(p)):
            if e.get("g_no"):
                g = int(e["g_no"])
                if g in enrich:
                    problems.append(f"G{g}: enriched twice ({p.name})")
                enrich[g] = e
            else:
                e["_file"] = p.stem
                extra.append(e)
    rows = []
    for g, b in sorted(base.items()):
        e = enrich.get(g)
        if e is None:
            problems.append(f"G{g}: no enrichment record")
            e = {}
        rows.append({"uid": f"G{g}", "g_no": g, "name": b["name"], "country": e.get("country") or b["country"] or None,
                     "place": b["place_raw"], "year_discovered": b["year_discovered_raw"], "type": b["type"],
                     **clean(e, problems)})
    nouwen = {e["n_no"]: e for e in json.load(open(CAT / "nouwen" / "nouwen1993.json"))}
    xws = {int(x["g_no"]): x for x in csv.DictReader(open(CAT / "nouwen" / "crosswalk.csv"))}
    for r in rows:
        if r["g_no"] in xws:
            apply_nouwen(r, nouwen[int(xws[r["g_no"]]["n_no"])], xws[r["g_no"]], problems)
    seen = set()
    for i, e in enumerate(extra, 1):
        key = (e.get("name") or "").lower()
        if key in seen:
            problems.append(f"new find {e.get('name')!r} listed twice, keeping first"); continue
        seen.add(key)
        rows.append({"uid": f"N{i}", "g_no": None, "name": e.get("name"), "country": e.get("country"),
                     "place": e.get("place") or e.get("name"), "year_discovered": e.get("year_discovered"),
                     "type": e.get("type"), **clean(e, problems)})

    for r in rows:
        r["condition_class"] = condition_class(r.get("condition"))
        r["possible_duplicate_of"] = POSSIBLE_DUPLICATES.get(r["uid"])
    with open(CAT / "dodecahedra.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(r[k], ensure_ascii=False) if isinstance(r[k], list) else r[k]) for k in FIELDS})
    feats = []
    for r in rows:
        if r["lat"] is None:
            continue
        props = {k: v for k, v in r.items() if k not in ("lat", "lon") and v not in (None, "", [])}
        if r["hole_diameters_mm"]:
            props["max_hole"] = max(r["hole_diameters_mm"])
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]}, "properties": props})
    (CAT / "dodecahedra.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, indent=0))
    print(f"{len(rows)} objects ({len(extra)} post-2021/extra), {len(feats)} mapped")
    for p in problems:
        print("  !", p)


if __name__ == "__main__":
    main()
