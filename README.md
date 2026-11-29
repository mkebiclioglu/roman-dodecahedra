# Roman dodecahedra: an open dataset and hypothesis tests

**Map: https://mkebiclioglu.github.io/roman-dodecahedra/** · **Dataset: https://huggingface.co/datasets/mkebiclioglu/roman-dodecahedra**

[![Hugging Face downloads](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fhuggingface.co%2Fapi%2Fdatasets%2Fmkebiclioglu%2Froman-dodecahedra%3Fexpand%3DdownloadsAllTime&query=%24.downloadsAllTime&label=HF%20downloads&style=flat-square)](https://huggingface.co/datasets/mkebiclioglu/roman-dodecahedra)

Gallo-Roman bronze dodecahedra (2nd–4th c. AD, ~130 known) have no agreed function. This repo compiles a sourced per-object dataset and tests 25 proposed explanations against it: where the objects were found, in what contexts, when, and how their holes are sized. The results go on an interactive map.

- `analysis/hypotheses.json`: pre-registered predictions for each hypothesis (committed before the results)
- `data/catalogue/`: object catalogue. The backbone is M. Guggenberger's list No.1–129 ([saegewerk.org](http://saegewerk.org/laboratory/dodekaeder-dodecahedron/), 2021), enriched with sourced find context, coordinates and measurements
- `data/layers/`: background layers clipped to the north-western provinces
- `scripts/`: reproducible build steps

## Data sources and licences
| Source | Use | Licence |
|---|---|---|
| Guggenberger, *Complete List of Finds* (2021) | object list (facts only, with attribution) | © M. Guggenberger |
| Nouwen 1993 catalogue, as reproduced by J. Thiel ([archived](https://web.archive.org/web/20001119160000/http://www.cpu.lu:80/gka/ddkat.htm)) | hole diameters, heights, weights, find circumstances for 77 objects | facts, with attribution |
| Per-object research (PAS records, excavation reports, museum pages) | coordinates, contexts, dates, new finds | sources listed per object |
| [Pleiades](https://pleiades.stoa.org) | Roman sites, peoples | CC BY 3.0 |
| [AWMC geodata](https://github.com/AWMC/geodata) | roads, walls, province boundaries c. AD 200 | ODbL 1.0 |
| [DARE](https://dh.gu.se/dare/) (Å. Åhlfeldt) | base map tiles | CC BY 4.0 |

Derived layers in `data/layers/` that come from AWMC are released under ODbL 1.0. Code in `scripts/`, `analysis/` and `site/` is MIT (see `LICENSE`).

## First results (2026-11-23)
138 objects: Guggenberger's 129 plus 9 newer or unlisted finds (e.g. Norton Disney 2023, Deonica 2021, Kortessem 2021). 115 are mapped, 112 of them to town level or better, and 71 have measured holes.

- **Where they turn up:** no more often near forts, sanctuaries, towns or roads than Roman sites in the same region (all p > 0.05).
- **Distribution:** 99% are in the north-western, Celtic-substrate provinces.
- **Find contexts:** mixed. Graves, hoards and sanctuaries make up 15% of known contexts; the rest are forts, towns, vici and villas.
- **Dates:** no peak in the 3rd-century crisis.
- **Hole sizes and latitude:** the spread of hole sizes (largest ÷ smallest) shrinks further north (ρ = −0.40, p = 0.014). This depends on the British finds: without them, p = 0.16.
- **Roman units:** whether holes follow Roman units can't be tested with this data (see `revisions` in `analysis/hypotheses.json`).
- **Scores:** no hypothesis is consistent with all of its predictions. 19 of 25 are contradicted. The sun-calendar, astronomical, sceptre-finial, temple-object, druidic-insignia and showpiece ideas come out "mixed".

Rebuild: `uv run python scripts/build_catalogue.py && uv run python analysis/run_tests.py`. Hugging Face export: `uv run --with pyarrow==26.0.0 python scripts/export_hf.py hf_export`. The map is deployed from `site/` by `.github/workflows/pages.yml`.
