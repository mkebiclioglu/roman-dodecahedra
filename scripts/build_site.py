"""Copy the built data into site/data/ for the static map (stdlib only; runs in CI)."""
import shutil
from pathlib import Path

OUT = Path("site/data")
shutil.rmtree(OUT, ignore_errors=True)
(OUT / "layers").mkdir(parents=True)
for p in Path("data/layers").glob("*.geojson"):
    shutil.copy(p, OUT / "layers" / p.name)
shutil.copy("data/catalogue/dodecahedra.geojson", OUT / "dodecahedra.geojson")
shutil.copy("analysis/hypotheses.json", OUT / "hypotheses.json")
if Path("analysis/results.json").exists():
    shutil.copy("analysis/results.json", OUT / "results.json")
print("site/data ready:", sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*.*")))
