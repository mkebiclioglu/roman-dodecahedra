# What were Roman dodecahedra used for?

[Explore the map](https://mkebiclioglu.github.io/roman-dodecahedra/) · [Browse the catalogue](data/catalogue/dodecahedra.csv) · [Download the dataset](https://huggingface.co/datasets/mkebiclioglu/roman-dodecahedra) · [Inspect the results](analysis/results.json)

These hollow bronze objects date to the second through fourth centuries CE. Their twelve faces have holes of different sizes. I collected **138 objects** and compared **25 proposed uses** with the locations, contexts, dates and measurements in the catalogue.

**No explanation met all its predictions.** The tests contradicted 19 proposals and gave mixed results for six. A mixed result leaves the question open.

## One test you can follow

If the objects were military equipment, you might expect to find them near forts more often than other Roman sites. Within five kilometers of a fort, the analysis found **26% of dodecahedron locations** and **32% of comparison sites** (p = 0.186). The evidence gives little support to this prediction. It cannot rule out individual soldiers using the objects.

1. Open [hypotheses.json](analysis/hypotheses.json) to see the predictions and the rules for scoring them.
2. Find `T1_military` in [results.json](analysis/results.json) for both the 5 km and 10 km comparisons.
3. Check the [object records](data/catalogue/dodecahedra.csv), including `coord_precision` and `coord_source`, against the [map](https://mkebiclioglu.github.io/roman-dodecahedra/).

## What the evidence covers

| Sample | What it tells us |
| --- | --- |
| 138 catalogued objects | Guggenberger’s 129 entries plus nine additional finds. |
| 115 mapped objects | 112 have a location at least as precise as a town. The spatial tests compare these with 2,505 Roman sites. |
| 61 known find contexts | Nine come from graves, hoards or sanctuaries. The rest span several settings, including forts, towns and villas. |
| 71 objects with measured holes | The measurements cover too narrow a range to distinguish a Roman unit standard from a common hole size. See the revisions in the predictions file. |

Almost all located finds come from the northwestern provinces. The analysis found no clear concentration around roads, towns or sanctuaries, and no peak during the third-century crisis.

One result depends heavily on the sample. Across 37 objects, the ratio of the largest hole to the smallest decreased with latitude (Spearman ρ = −0.40, p = 0.014). Excluding British finds weakened the evidence (p = 0.16).

## Rebuild the catalogue and tests

Use Python 3.12 or later and [uv](https://docs.astral.sh/uv/). Run these commands from the repository root. They regenerate the catalogue files and [analysis/results.json](analysis/results.json).

```bash
uv run python scripts/build_catalogue.py
uv run python analysis/run_tests.py
```

The November 23, 2026 analysis reports `n_objects = 138` and `n_located = 112`. The latter counts locations suitable for the spatial tests. To prepare a separate dataset export, run `uv run --with pyarrow==26.0.0 python scripts/export_hf.py hf_export`.

## Data sources and licenses

| Source | Use | License |
|---|---|---|
| Guggenberger, [*Complete List of Finds*](http://saegewerk.org/laboratory/dodekaeder-dodecahedron/) (2021) | object list (facts only, with attribution) | © M. Guggenberger |
| Nouwen 1993 catalogue, as reproduced by J. Thiel ([archived](https://web.archive.org/web/20001119160000/http://www.cpu.lu:80/gka/ddkat.htm)) | hole diameters, heights, weights, find circumstances for 77 objects | facts, with attribution |
| Per-object research (PAS records, excavation reports, museum pages) | coordinates, contexts, dates, new finds | sources listed per object |
| [Pleiades](https://pleiades.stoa.org) | Roman sites, peoples | CC BY 3.0 |
| [AWMC geodata](https://github.com/AWMC/geodata) | roads, walls, province boundaries c. AD 200 | ODbL 1.0 |
| [DARE](https://dh.gu.se/dare/) (Å. Åhlfeldt) | base map tiles | CC BY 4.0 |

Derived layers in `data/layers/` that come from AWMC are released under ODbL 1.0. Code in `scripts/`, `analysis/` and `site/` is MIT (see [LICENSE](LICENSE)).
