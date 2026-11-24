"""Parse Guggenberger's 'Complete List of Finds' (saegewerk.org) into a CSV.

Usage: python scripts/parse_guggenberger.py <saved_page.html> <out.csv>
Source: http://saegewerk.org/laboratory/dodekaeder-dodecahedron/ (M. Guggenberger, last update 12.1.2021)
"""
import csv, html, re, sys

COUNTRY = {"B": "BE", "D": "DE", "F": "FR", "GB": "GB", "L": "LU", "NL": "NL", "A": "AT", "CH": "CH", "HUN": "HU"}

def text_of(path):
    t = open(path, encoding="utf-8", errors="replace").read()
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    t = re.sub(r"<br\s*/?>|</p>|</tr>|</li>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"[ \t]+", " ", t)

def main(src, out):
    t = text_of(src)
    pat = re.compile(
        r"Dodecahedron Guggenberger No\.(\d+) (.+?)\s*\nplace of discovery: (.+?)\s*,?\s*"
        r"\(year of discovery:\s*(.+?)\),\s*type (\S+)")
    rows = []
    for m in pat.finditer(t):
        num, name, place, year, typ = (g.strip() for g in m.groups())
        unknown = place.lower().startswith("unknown")
        cc = None
        tail = re.sub(r"\(.*?\)", "", place).strip(" ,")
        last = tail.split(",")[-1].strip().rstrip("?")
        if last in COUNTRY:
            cc = COUNTRY[last]
        else:
            g = re.search(r"\((\w+)\??\)", place)
            guess = {"France": "FR", "Germany": "DE", "England": "GB", "Austria": "AT"}
            if g and g.group(1) in guess:
                cc = guess[g.group(1)]
        rows.append({
            "g_no": int(num), "name": name, "place_raw": place,
            "provenance_known": not unknown and "?" not in place.split(",")[0],
            "country": cc, "year_discovered_raw": year, "type": typ.rstrip(","),
        })
    rows.sort(key=lambda r: r["g_no"])
    assert [r["g_no"] for r in rows] == list(range(1, 130)), "expected No.1-129"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f"wrote {len(rows)} rows")

if __name__ == "__main__":
    main(*sys.argv[1:3])
