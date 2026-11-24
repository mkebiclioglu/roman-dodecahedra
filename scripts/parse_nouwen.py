"""Parse the Nouwen (1993) catalogue as reproduced by J. Thiel on cpu.lu/gka (archived) into JSON.

Usage: python scripts/parse_nouwen.py <ddkat.htm> data/catalogue/nouwen/nouwen1993.json
Source: https://web.archive.org/web/20001119160000/http://www.cpu.lu:80/gka/ddkat.htm
  "Nouwen Robert, De Romeinse pentagon-dodecaëder: Mythe en Enigma, Publikaties van het
   Gallo-Romeins Museum Tongeren 45 (1993)", abridged and corrected. Finds up to 31.12.1992.
Heights: two values = with knobs - without knobs (mm); holes in ascending order (mm).
"""
import html, json, re, sys


def text_of(path):
    t = open(path, encoding="latin-1").read()
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    t = re.sub(r"<br\s*/?>|</p>|</tr>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", t))


def heights(raw):
    """-> (width_with_knobs_mm, height_without_knobs_mm, note)"""
    if not raw:
        return None, None, None
    s = raw.replace(",", ".").replace("?", "").replace("noch", "").strip()
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s)]
    if not nums:
        return None, None, None
    if max(nums) < 15:  # given in cm
        nums = [n * 10 for n in nums]
    if len(nums) >= 2:
        return nums[0], nums[1], None
    return None, nums[0], "single height value (with/without knobs not stated)" + ("; fragment" if "noch" in raw else "")


def main(src, out):
    t = text_of(src)
    t = t[t.index(" 1 Fundort"):]
    parts = re.split(r"\n\s*(\d{1,3}) Fundort:?\s*", "\n" + t)
    rows = []
    for i in range(1, len(parts), 2):
        body = parts[i + 1]

        def f(label, nxt):
            m = re.search(label + r"\s*:?\s*(.*?)\s*(?=" + nxt + ")", body, re.S)
            v = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
            return None if v in ("", "Unbekannt.", "?") else v

        hb = re.search(r"Durchmesser\s+Öffnungen(.*?)Paare(.*?)Verzierung", body, re.S)
        holes = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", hb.group(1))] if hb else []
        pairs = [int(x) for x in re.findall(r"\d+", hb.group(2))] if hb else []
        w, h, hnote = heights(f("Höhe", "Gewicht"))
        g = f("Gewicht", "Durchmesser")
        rows.append({
            "n_no": int(parts[i]), "fundort": re.sub(r"\s+", " ", body.split("Aufbewahrungsort")[0]).strip(" ,"),
            "museum": f("Aufbewahrungsort", "Inventarnummer"), "inventory_no": f("Inventarnummer", "Höhe"),
            "width_mm": w, "height_mm": h, "height_note": hnote,
            "weight_g": float(re.findall(r"\d+(?:\.\d+)?", g.replace(",", "."))[0]) if g and re.search(r"\d", g) else None,
            "hole_diameters_mm": holes, "hole_pairs": pairs if len(pairs) == len(holes) else [],
            "decoration": f("Verzierung", "Zustand"), "condition": f("Zustand", "Fundumstände"),
            "find_circumstances": f("Fundumstände", "Datierung"), "dating": f("Datierung", "Bibliographie"),
            "bibliography": f("Bibliographie", r"$"),
        })
    json.dump(rows, open(out, "w"), indent=1, ensure_ascii=False)
    print(f"wrote {len(rows)} entries")


if __name__ == "__main__":
    main(*sys.argv[1:3])
