"""Export the catalogue as a Hugging Face dataset folder (parquet + csv + dataset card).

Usage: uv run --with pyarrow==26.0.0 python scripts/export_hf.py <out_dir>
Run scripts/build_catalogue.py and analysis/run_tests.py first.
"""
import csv, json, shutil, sys
from datetime import date
from pathlib import Path

import pandas as pd

INT_COLS = ["g_no", "date_from", "date_to", "knob_count"]
FLOAT_COLS = ["lat", "lon", "height_mm", "width_mm", "weight_g"]


def load():
    rows = list(csv.DictReader(open("data/catalogue/dodecahedra.csv")))
    for r in rows:
        for k in ("hole_diameters_mm", "hole_pairs", "sources"):
            r[k] = json.loads(r[k] or "[]")
        for k in INT_COLS:
            r[k] = int(float(r[k])) if r[k] not in ("", None) else None
        for k in FLOAT_COLS:
            r[k] = float(r[k]) if r[k] not in ("", None) else None
        for k, v in list(r.items()):
            if v == "":
                r[k] = None
        h = r["hole_diameters_mm"]
        r["n_holes"] = len(h)
        r["hole_min_mm"] = min(h) if h else None
        r["hole_max_mm"] = max(h) if h else None
        r["hole_mean_mm"] = round(sum(h) / len(h), 2) if h else None
        r["hole_ratio"] = round(max(h) / min(h), 3) if h else None
        r["holes_complete"] = len(h) == 12
        r["source_ids"] = [f"{r['uid']}-S{i}" for i in range(1, len(r["sources"]) + 1)]
    return rows


def validate(rows):
    uids = [r["uid"] for r in rows]
    assert len(set(uids)) == len(uids), "duplicate uid"
    for r in rows:
        if r["coord_precision"] == "none":
            assert r["lat"] is None and r["lon"] is None, r["uid"]
        else:
            assert 35 < r["lat"] < 60 and -12 < r["lon"] < 30, r["uid"]
        assert all(4 <= h <= 45 for h in r["hole_diameters_mm"]), r["uid"]
        assert len(r["hole_diameters_mm"]) <= 12, r["uid"]
        if r["date_from"] is not None:
            assert r["date_from"] <= r["date_to"], r["uid"]
        assert r["sources"], f"{r['uid']} has no sources"


def main(out):
    out = Path(out)
    shutil.rmtree(out, ignore_errors=True)
    (out / "data").mkdir(parents=True)
    rows = load()
    validate(rows)
    order = ["uid", "g_no", "name", "country", "place", "ancient_site", "lat", "lon", "coord_precision", "coord_source",
             "find_context", "context_notes", "date_from", "date_to", "date_kind", "date_basis", "year_discovered", "type",
             "height_mm", "width_mm", "weight_g", "n_holes", "holes_complete", "hole_diameters_mm", "hole_pairs",
             "hole_min_mm", "hole_max_mm", "hole_mean_mm", "hole_ratio", "knob_count", "decoration", "condition",
             "condition_class", "material_notes", "museum", "inventory_no", "pas_id", "image_url",
             "possible_duplicate_of", "sources", "source_ids", "notes"]
    df = pd.DataFrame(rows)[order]
    for k in INT_COLS:
        df[k] = df[k].astype("Int64")
    df.to_parquet(out / "data/objects.parquet", index=False)
    flat = df.copy()
    for k in ("hole_diameters_mm", "hole_pairs", "sources", "source_ids"):
        flat[k] = flat[k].map(lambda v: json.dumps(list(v), ensure_ascii=False))
    flat.to_csv(out / "data/objects.csv", index=False)

    holes = [{"uid": r["uid"], "hole_index": i, "diameter_mm": d,
              "pair_id": r["hole_pairs"][i - 1] if len(r["hole_pairs"]) == len(r["hole_diameters_mm"]) else None,
              "lat": r["lat"], "coord_precision": r["coord_precision"], "height_mm": r["height_mm"]}
             for r in rows for i, d in enumerate(r["hole_diameters_mm"], 1)]
    hdf = pd.DataFrame(holes)
    hdf["pair_id"] = hdf["pair_id"].astype("Int64")
    hdf.to_parquet(out / "data/holes.parquet", index=False)
    hdf.to_csv(out / "data/holes.csv", index=False)

    srcs = [{"source_id": f"{r['uid']}-S{i}", "uid": r["uid"], "source": s, "is_url": s.startswith("http")}
            for r in rows for i, s in enumerate(r["sources"], 1)]
    pd.DataFrame(srcs).to_parquet(out / "data/sources.parquet", index=False)
    pd.DataFrame(srcs).to_csv(out / "data/sources.csv", index=False)

    hyp = json.load(open("analysis/hypotheses.json"))
    res = json.load(open("analysis/results.json"))
    with open(out / "data/hypotheses.jsonl", "w") as f:
        rmap = {h["id"]: h for h in res["hypotheses"]}
        for h in hyp["hypotheses"]:
            f.write(json.dumps({**h, "score": rmap[h["id"]]["score"], "verdict": rmap[h["id"]]["verdict"],
                                "matches": rmap[h["id"]]["matches"]}, ensure_ascii=False) + "\n")
    tests = {k: {kk: vv for kk, vv in v.items() if kk != "chart"} for k, v in res["tests"].items()}
    (out / "data/tests.json").write_text(json.dumps({"descriptions": hyp["tests"], "decision_rules": hyp["decision_rules"],
                                                    "revisions": hyp["revisions"], "results": tests,
                                                    "generated": res["generated"]}, indent=1, ensure_ascii=False))

    stats = {
        "n": len(df), "n_g": int(df["g_no"].notna().sum()), "n_new": int(df["g_no"].isna().sum()),
        "mapped": int(df["lat"].notna().sum()), "precise": int(df["coord_precision"].isin(["exact", "site"]).sum()),
        "holes12": int(df["holes_complete"].sum()), "any_holes": int((df["n_holes"] > 0).sum()), "n_hole_rows": len(hdf),
        "height": int(df["height_mm"].notna().sum()), "weight": int(df["weight_g"].notna().sum()),
        "ctx_known": int((~df["find_context"].isin(["unknown"])).sum()),
        "dated_ctx": int((df["date_kind"] == "context").sum()), "n_sources": len(srcs),
        "contexts": df["find_context"].value_counts().to_dict(), "countries": df["country"].value_counts().to_dict(),
    }
    (out / "README.md").write_text(card(stats, res))
    print(json.dumps(stats, indent=1, ensure_ascii=False))


def card(s, res):
    ctx = ", ".join(f"{k} {v}" for k, v in s["contexts"].items())
    cc = ", ".join(f"{k} {v}" for k, v in s["countries"].items())
    verdicts = "\n".join(f"| {h['id']} | {h['name']} | {h['score']:+.1f} | {h['verdict']} |"
                         for h in sorted(res["hypotheses"], key=lambda h: -h["score"]))
    return f"""---
license: cc-by-4.0
pretty_name: Roman Dodecahedra Catalogue
language:
- en
tags:
- archaeology
- roman-empire
- geospatial
- cultural-heritage
- tabular
size_categories:
- n<1K
task_categories:
- tabular-classification
configs:
- config_name: objects
  default: true
  data_files: data/objects.parquet
- config_name: holes
  data_files: data/holes.parquet
- config_name: sources
  data_files: data/sources.parquet
---

# Roman Dodecahedra Catalogue

This is a sourced, per-object catalogue of **Gallo-Roman bronze dodecahedra**. These are hollow, 12-faced bronze objects from the 2nd–4th c. AD, each with a round hole of a different size in every face and a knob at each corner. Their function is unknown, and no ancient text mentions them.

The catalogue has **{s['n']} objects**: Michael Guggenberger's numbered list (No.1–129, {s['n_g']} objects) and {s['n_new']} finds published after 2021 or missing from that list, such as Norton Disney (2023), Deonica (Serbia, 2021), Kortessem (Belgium, 2021) and Portable Antiquities Scheme (PAS) records. Each object has, where a source supports it: coordinates with a precision level, find context, Roman date, dimensions, weight, every measured hole diameter, condition, museum, and its sources.

- Interactive map and statistical tests: https://mkebiclioglu.github.io/roman-dodecahedra/
- Code, pre-registered hypotheses and build scripts: https://github.com/mkebiclioglu/roman-dodecahedra

## Coverage

| | count |
|---|---|
| Objects | {s['n']} |
| With coordinates (town level or better, or region) | {s['mapped']} |
| Located to an exact findspot or a named Roman site | {s['precise']} |
| With a known find context | {s['ctx_known']} |
| With a dated Roman find context | {s['dated_ctx']} |
| With height / weight | {s['height']} / {s['weight']} |
| With any hole measurements / all 12 holes | {s['any_holes']} / {s['holes12']} |
| Hole measurements (rows in `holes`) | {s['n_hole_rows']} |
| Source citations (rows in `sources`) | {s['n_sources']} |

- **Find contexts:** {ctx}
- **Countries (modern):** {cc}

## Configs

```python
from datasets import load_dataset
objects = load_dataset("mkebiclioglu/roman-dodecahedra", "objects", split="train")
holes   = load_dataset("mkebiclioglu/roman-dodecahedra", "holes", split="train")    # one row per measured hole
sources = load_dataset("mkebiclioglu/roman-dodecahedra", "sources", split="train")  # one row per citation
```

CSV copies are in `data/*.csv`. The 25 hypotheses about the objects' function, with their pre-registered predictions and scores, are in `data/hypotheses.jsonl`. Test definitions, decision rules, revisions and results are in `data/tests.json`.

## Fields (`objects`)

| field | meaning |
|---|---|
| `uid` | stable id: `G<n>` = Guggenberger No.n; `N<n>` = find not in that list |
| `g_no` | Guggenberger number (null for newer finds) |
| `name`, `place`, `country` | object name as listed, place of discovery as published, modern ISO country code (corrected where the list was wrong, e.g. Maastricht → NL) |
| `ancient_site` | Roman site name, if known |
| `lat`, `lon` | WGS84. **Read together with `coord_precision`** |
| `coord_precision` | `exact` (published findspot or PAS 1 km square) · `site` (named fort, villa, cemetery, insula) · `town` (modern municipality only) · `region` (county or département) · `none` (unprovenanced; lat/lon null) |
| `coord_source` | how the coordinates were obtained |
| `find_context` | `grave`, `hoard`, `sanctuary_temple`, `military`, `vicus`, `settlement_town`, `villa_rural`, `river_water`, `bath`, `workshop`, `stray_detector`, `unknown` |
| `context_notes` | context details; entries prefixed `Nouwen:` quote Nouwen 1993 (in German) |
| `date_from`, `date_to` | Roman date range (AD), **not** the year of discovery |
| `date_kind` | `context` = dated find context or deposit; `object` = dated only typologically or by a museum or PAS period (weaker) |
| `date_basis` | where the date comes from |
| `year_discovered` | modern discovery year as published (free text, e.g. "before 1873") |
| `type` | Guggenberger/Greiner typology (1a, 1b, 2a, … 6) |
| `height_mm` | height **without** knobs where known (see `notes` when only one value was published) |
| `width_mm` | overall size **with** knobs |
| `weight_g` | weight; low values are fragments |
| `hole_diameters_mm` | all measured hole diameters (mm). Nouwen lists them in ascending order |
| `hole_pairs` | Nouwen's pair id for each hole in `hole_diameters_mm` (opposite faces share an id), where published |
| `n_holes`, `holes_complete`, `hole_min_mm`, `hole_max_mm`, `hole_mean_mm`, `hole_ratio` | derived from the hole list (`hole_ratio` = max ÷ min) |
| `decoration`, `condition` | as published (some in German, from Nouwen) |
| `condition_class` | normalised: `complete`, `damaged`, `fragment` (null if unknown) |
| `museum`, `inventory_no`, `pas_id`, `image_url` | holding institution, inventory number, PAS record id, image link |
| `possible_duplicate_of` | uid of an entry that may be the same object (flagged in the literature, unconfirmed) |
| `sources`, `source_ids` | citations / URLs supporting the record (also in the `sources` config) |
| `notes` | caveats, conflicting measurements, and errors found in the source lists |

## Provenance and method

1. **Backbone:** M. Guggenberger, *Complete List of Finds No.1–129*, last updated 12.1.2021 ([saegewerk.org](http://saegewerk.org/laboratory/dodekaeder-dodecahedron/)). It gives name, place, discovery year and type only.
2. **Measurements and find circumstances:** R. Nouwen, *De Romeinse pentagon-dodecaëder: Mythe en enigma* (Tongeren 1993), as reproduced in abridged and corrected form by J. Thiel ([archived](https://web.archive.org/web/20001119160000/http://www.cpu.lu:80/gka/ddkat.htm)). It covers 77 objects and is matched to Guggenberger numbers through a published crosswalk (`data/catalogue/nouwen/crosswalk.csv` in the GitHub repo). Six assignments of unprovenanced museum pieces are made by elimination and flagged there.
3. **Per-object research:** PAS records (mostly through the Wayback Machine), excavation reports, museum collections, Greiner 1996, Guggenberger 2001, Inrap and Wikimedia Commons. Every non-null fact is backed by a citation in `sources`. Gaps are left null; values were not imputed or estimated.

Where sources disagree (e.g. Greiner vs Nouwen measurements for Carnuntum 1, discovery years), the record keeps one value and describes the conflict in `notes`.

## Known limitations

- **Survivorship and reporting bias.** Finds reflect where people excavate and where metal-detecting is legal (e.g. Britain and the Netherlands vs France), not only Roman distribution.
- **Many old finds lack provenance or context.** 23 objects have no usable location, and about 60 have no known find context.
- **Town-level coordinates** (most of the dataset) can be several km from the true findspot. Don't use them for analyses at a finer scale.
- **Measurement conventions differ** between Nouwen, Greiner and PAS (e.g. height with or without knobs). Holes are mostly rounded to 0.5–1 mm.
- **Possible duplicates** are flagged, not merged (`possible_duplicate_of`).
- **Hypothesis scores** in `hypotheses.jsonl` come from a coarse pre-registered scoring scheme. See `tests.json` for the actual statistics, p-values and robustness checks.

## Hypothesis scores (snapshot {res['generated']})

| id | hypothesis | score | verdict |
|---|---|---|---|
{verdicts}

## Licence and attribution

The compilation is released under **CC BY 4.0**. Facts are drawn from the sources above, which should be credited when used, especially Guggenberger (2021) and Nouwen (1993). Base layers used for the map (Pleiades, AWMC, DARE) are not part of this dataset.

## Citation

```bibtex
@dataset{{roman_dodecahedra_{date.today().year},
  title  = {{Roman Dodecahedra Catalogue}},
  author = {{mkebiclioglu}},
  year   = {{{date.today().year}}},
  url    = {{https://huggingface.co/datasets/mkebiclioglu/roman-dodecahedra}},
  note   = {{Compiled from Guggenberger (2021), Nouwen (1993) and per-object sources}}
}}
```
"""


if __name__ == "__main__":
    main(sys.argv[1])
