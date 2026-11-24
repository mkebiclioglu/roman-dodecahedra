"""Build clipped background layers for the north-western provinces.

Usage: uv run python scripts/build_layers.py <download_dir>

Expects in <download_dir>:
  pleiades-places.csv.gz   https://atlantides.org/downloads/pleiades/dumps/pleiades-places-latest.csv.gz  (CC BY 3.0)
  awmc_roads.geojson       AWMC geodata Cultural-Data/roads/roads.geojson                                  (ODbL)
  awmc_walls.geojson       AWMC geodata Cultural-Data/walls/walls.geojson                                  (ODbL)
  provinces_200.geojson    AWMC geodata political_shading/roman_empire_ce_200_provinces                    (ODbL)
Writes data/layers/*.geojson
"""
import csv, gzip, json, sys
from pathlib import Path
from shapely.geometry import shape, mapping, box, Point

BBOX = (-11.0, 40.0, 26.0, 59.0)  # lon_min, lat_min, lon_max, lat_max
CLIP = box(*BBOX)
OUT = Path("data/layers")

# Pleiades feature types -> our site classes (first match wins, in this order)
SITE_CLASSES = [
    ("military", {"fort", "fort-2", "fortlet", "military-installation-or-camp-temporary", "military-base", "tower-defensive"}),
    ("sanctuary", {"temple", "temple-2", "sanctuary", "shrine"}),
    ("cemetery", {"cemetery", "tomb", "tumulus"}),
    ("hillfort_oppidum", {"hillfort", "oppidum", "fortified-settlement"}),
    ("villa", {"villa", "estate"}),
    ("town", {"settlement", "urban", "townhouse", "forum", "amphitheatre", "theatre", "city-wall", "city-gate"}),
    ("road_station", {"station"}),
]
ROMAN_KEYS = {"roman", "late-antique", "roman-early-empire", "roman-middle-empire", "roman-late-empire", "late-roman"}

# Label positions for provinces c. AD 200 (placed by hand inside each province): (name, lon, lat)
LABELS = [
    ("Britannia", -1.5, 52.6), ("Germania Inferior", 6.2, 51.3), ("Germania Superior", 8.0, 48.9),
    ("Belgica", 3.6, 49.8), ("Lugdunensis", 1.0, 47.8), ("Aquitania", 0.4, 45.3),
    ("Narbonensis", 4.2, 43.9), ("Raetia", 10.6, 47.8), ("Noricum", 14.2, 47.3),
    ("Pannonia Superior", 16.6, 46.9), ("Pannonia Inferior", 18.9, 46.3), ("Dalmatia", 17.0, 43.9),
    ("Italia", 11.5, 44.6), ("Tarraconensis", -2.0, 41.8),
    ("Alpes Poeninae", 7.4, 46.15),
    ("Moesia Superior", 21.3, 43.8), ("Dacia", 23.5, 46.0),
]


def site_class(types):
    for name, s in SITE_CLASSES:
        if types & s:
            return name
    return None


def pleiades(src):
    csv.field_size_limit(10**8)
    feats, peoples = [], []
    for r in csv.DictReader(gzip.open(src, "rt")):
        try:
            lat, lon = float(r["reprLat"]), float(r["reprLong"])
        except ValueError:
            continue
        if not CLIP.contains(Point(lon, lat)) or r["title"].startswith("Withdrawn"):
            continue
        types = {t.strip() for t in r["featureTypes"].split(",") if t.strip()}
        periods = {t.strip() for t in r["timePeriodsKeys"].split(",")}
        props = {"pid": r["id"], "title": r["title"], "types": sorted(types),
                 "precision": r["locationPrecision"], "minDate": r["minDate"], "maxDate": r["maxDate"]}
        if "people" in types:
            peoples.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
                            "properties": props})
            continue
        if r["locationPrecision"] != "precise" or not (periods & ROMAN_KEYS):
            continue
        cls = site_class(types)
        if cls:
            props["class"] = cls
            feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
                          "properties": props})
    return feats, peoples


def clip_lines(src, keep_props=()):
    out = []
    for f in json.load(open(src))["features"]:
        if not f.get("geometry"):
            continue
        g = shape(f["geometry"]).intersection(CLIP)
        if g.is_empty:
            continue
        g = g.simplify(0.002, preserve_topology=False)
        out.append({"type": "Feature", "geometry": mapping(g),
                    "properties": {k: f["properties"].get(k) for k in keep_props}})
    return out


def provinces(src):
    """AWMC ships AD 200 province *boundaries* as unnamed linework (the lines don't close into
    polygons), so we draw the lines and add one label point per province."""
    lines = clip_lines(src)
    labels = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
               "properties": {"name": name}} for name, lon, lat in LABELS if CLIP.contains(Point(lon, lat))]
    return lines, labels


def write(name, feats):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{name}.geojson"
    p.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
    print(f"{p}: {len(feats)} features, {p.stat().st_size // 1024} KB")


def main(dl):
    dl = Path(dl)
    sites, peoples = pleiades(dl / "pleiades-places.csv.gz")
    write("roman_sites", sites)
    write("peoples", peoples)
    write("roads", clip_lines(dl / "awmc_roads.geojson", ("Major_or_M", "Known_or_a")))
    write("walls", clip_lines(dl / "awmc_walls.geojson"))
    lines, labels = provinces(dl / "provinces_200.geojson")
    write("province_boundaries", lines)
    write("province_labels", labels)


if __name__ == "__main__":
    main(sys.argv[1])
