# Roman dodecahedra: an open dataset and hypothesis tests

Gallo-Roman bronze dodecahedra (2nd–4th c. AD, ~130 known) have no agreed function. This repo compiles a sourced per-object dataset and tests 25 proposed explanations against it: where the objects were found, in what contexts, when, and how their holes are sized. The results go on an interactive map.

- `analysis/hypotheses.json`: pre-registered predictions for each hypothesis (committed before the results)
- `data/catalogue/`: object catalogue. The backbone is M. Guggenberger's list No.1–129 ([saegewerk.org](http://saegewerk.org/laboratory/dodekaeder-dodecahedron/), 2021), enriched with sourced find context, coordinates and measurements
- `data/layers/`: background layers clipped to the north-western provinces
- `scripts/`: reproducible build steps

## Data sources and licences
| Source | Use | Licence |
|---|---|---|
| Guggenberger, *Complete List of Finds* (2021) | object list (facts only, with attribution) | © M. Guggenberger |
| [Pleiades](https://pleiades.stoa.org) | Roman sites, peoples | CC BY 3.0 |
| [AWMC geodata](https://github.com/AWMC/geodata) | roads, walls, province boundaries c. AD 200 | ODbL 1.0 |
| [DARE](https://dh.gu.se/dare/) (Å. Åhlfeldt) | base map tiles | CC BY 4.0 |

Derived layers in `data/layers/` that come from AWMC are released under ODbL 1.0.
