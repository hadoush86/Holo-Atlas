"""Georgia: product specifications of the 33 appellations of origin (National Wine Agency, "Download file" on each
appellation page; English text). Adds to each ge-* region:
  - grapes.permitted: the varieties named in section "Vine varieties", linked to VIVC grape ids
  - location: a point (approx) from the coordinates the specification states, checked against the place it names;
    else the centroid of the villages it lists (GeoNames gazetteer, CC BY 4.0); else its named village/municipality.
    Where the specification lists 3+ villages, an outline is drawn as the hull of those villages buffered 1.5 km,
    flagged approx (it is not the legal limit, which the specifications give as a description, not a map).
  - viticulture.altitude_m: vineyard altitude range the specification sets
Inputs: pipeline/raw/ge_nwa/spec_<page>.pdf (spec_text.json), ge_103x.txt (pages without a file), geonames/GE.txt
Run: .venv/bin/python pipeline/src/ge_specs.py   (after ge_nwa.py; then build_web as usual)
"""
import json, math, re, unicodedata
from pathlib import Path
import pdfplumber
from shapely.geometry import MultiPoint, mapping
from shapely.ops import transform
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline/raw/ge_nwa"
REG = ROOT / "data/regions"
BND = ROOT / "data/boundaries/ge"
ACC = "2026-12-11"
GN_SRC = {"url": "https://download.geonames.org/export/dump/GE.zip", "title": "GeoNames gazetteer, Georgia (GE.zip)",
          "publisher": "GeoNames (CC BY 4.0)", "accessed": ACC, "tier": "secondary"}

# variety names as the specifications write them -> grape ids in data/grapes (checked by hand against VIVC)
VARIETY = {
    "rkatsiteli": "rkatsiteli", "kakhuri mtsvane": "mtsvane-kakhuri", "mtsvane kakhuri": "mtsvane-kakhuri",
    "mtsvane": "mtsvane-kakhuri", "khikhvi": "khikhvi", "kisi": "kisi", "saperavi budeshuri": "saperavi-budeshuriseburi",
    "saperavi": "saperavi", "chinuri": "chinuri", "goruli mtsvane": "goruli-mtsvane", "aligote": "aligote",
    "cabernet sauvignon": "cabernet-sauvignon", "ojaleshi": "ojaleshi", "usakhelouri": "usakheluri", "usakheluri": "usakheluri",
    "aleksandrouli": "alexandroouli", "alexandrouli": "alexandroouli", "alexandroouli": "alexandroouli", "mujuretuli": None,
    "tsolikouri": "tsolikouri", "tsitska": "tsitska", "krakhuna": "krakhuna", "otskhanuri sapere": "otskhanuri-sapere",
    "asuretuli shavi": "asuretuli-shavi", "takveri": "tavkveri", "tavkveri": "tavkveri", "shavkapito": "shavkapito",
    "chitistvala": None, "kakhuri mtsvivani": None,
}


def n(s):
    s = re.sub(r"[’'ʼ`‘]", "", s)
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip()


def gazetteer():
    places = {}
    for line in open(ROOT / "pipeline/raw/geonames/GE.txt", encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if f[6] not in ("P", "A"):
            continue
        rec = (float(f[4]), float(f[5]), f[6], f[7], int(f[14] or 0))
        for nm in {f[1], f[2], *f[3].split(",")}:
            if nm and re.match(r"^[A-Za-z’'ʼ` -]+$", unicodedata.normalize("NFKD", nm).encode("ascii", "ignore").decode() if nm.isascii() else nm):
                k = n(nm)
                places.setdefault(k, []).append(rec)
            elif nm and re.match(r"^[\u10D0-\u10FF -]+$", nm):
                places.setdefault("ka:" + nm.strip(), []).append(rec)
    return places


def find(places, name, near=None):
    """Populated place by name; with several, the one nearest `near` (lat, lon) or the most populous."""
    k = n(name)
    c = [p for p in places.get(k, []) + places.get(k + " i", []) if p[2] == "P"] or places.get(k, [])
    if not c:
        return None
    if near:
        return min(c, key=lambda p: (p[0] - near[0]) ** 2 + (p[1] - near[1]) ** 2)
    return max(c, key=lambda p: p[4])


KA_VARIETY = {  # Georgian stems (case endings vary) -> grape id or None (not in the grape list yet) with Latin name
    "ცოლიკოურ": ("tsolikouri", "Tsolikouri"), "ციცქ": ("tsitska", "Tsitska"), "კრახუნ": ("krakhuna", "Krakhuna"),
    "ოცხანური საფერ": ("otskhanuri-sapere", "Otskhanuri Sapere"), "ალექსანდროულ": ("alexandroouli", "Aleksandrouli"),
    "მუჯურეთულ": (None, "Mujuretuli"), "კაბისტონ": (None, "Kabistoni"), "ძელშავ": (None, "Dzelshavi"),
    "საფერავ": ("saperavi", "Saperavi"),
}
MISSING_WHY = ("VIVC lists Mujuretuli as a synonym of Aleksandrouli although Georgian law names them as two varieties; "
               "Kabistoni and Dzelshavi match several VIVC varieties; Chitistvala and Kakhuri Mtsvivani are not resolved to a VIVC record")
KA_MUNI = {"ბაღდათ": "Baghdati", "ცაგერ": "Tsageri", "თერჯოლ": "Terjola", "ამბროლაურ": "Ambrolauri", "ონ": "Oni", "ზესტაფონ": "Zestaponi"}


def find_ka(places, word, near):
    """Georgian village name in a declined form (dative -ს, genitive -ის): try the bare form and nominative -ი."""
    w = word.strip(" „“\"")
    w = re.sub(r"^(?:ქალაქ|სოფელ)\S*\s+", "", w)
    forms = [w]
    for suf in ("ის", "ს"):
        if w.endswith(suf):
            b = w[: -len(suf)]
            forms += [b, b + "ი", b + "ა"]
    for f in forms:
        c = places.get("ka:" + f) or places.get("ka:" + f.replace(" ", " "))
        if c:
            c = [p for p in c if p[2] == "P"] or c
            return min(c, key=lambda p: (p[0] - near[0]) ** 2 + (p[1] - near[1]) ** 2) if near else max(c, key=lambda p: p[4])
    return None


def georgian(places, grapes, f, page):
    """The 2024-25 appellations (Obcha, Lechkhumi, Racha, Sazanos Otskhanuri) publish a Georgian specification only."""
    with pdfplumber.open(RAW / ("spec_ka_%s.pdf" % page)) as p:
        t = "\n".join((pg.extract_text() or "") for pg in p.pages)
    sec = lambda h: (lambda m: re.sub(r"\s+", " ", m.group(1)) if m else "")(re.search(r"\n\s*\d+\.\s*[^\n]*" + h + r"[^\n]*\n(.*?)(?=\n\s*\d+\.\s)", t, re.S))
    area, var = sec("გეოგრაფიული"), sec("ჯიშ")
    r = json.loads(f.read_text())
    src = {"url": "https://wine.gov.ge/Ge/Wine/%s" % page, "title": "ღვინის ეროვნული სააგენტო: %s, specification (Georgian; Download file)" % r["name"]["local"],
           "publisher": "National Wine Agency of Georgia", "accessed": ACC, "tier": "official",
           "note": "Georgian text only; variety and place names transliterated for this app."}
    found, missing = [], []
    for stem, (gid, latin) in KA_VARIETY.items():
        if stem in var and not (stem == "საფერავ" and "ოცხანური საფერ" in var and var.count("საფერ") == var.count("ოცხანური საფერ")):
            (found.append(gid) if gid in grapes else missing.append(latin))
    if found or missing:
        r["grapes"] = {"permitted": list(dict.fromkeys(found)), "unresolved": missing,
                       "note": "Varieties named in the specification's section on vine varieties (Georgian text; shares and blending limits are in the text)."
                       + (" Not linked: " + ", ".join(missing) + " (" + MISSING_WHY + ")." if missing else ""),
                       "rule_text": var[:600], "sources": [src]}
    m = re.search(r"(\d{2,4})\s*[-–]\s*(\d{2,4})\s*მ", area) or re.search(r"(\d{2,4})\s*[-–]\s*(\d{2,4})\s*მ", t)
    if m and int(m.group(2)) > int(m.group(1)):
        r.setdefault("viticulture", {})["altitude_m"] = {"value": [int(m.group(1)), int(m.group(2))], "unit": "m", "sources": [src],
                                                         "note": "Altitude range given in the specification."}
    muni = [lat for stem, lat in KA_MUNI.items() if re.search(r"(?<![\u10D0-\u10FF])" + stem + r"(?:ის|ი)(?![\u10D0-\u10FF])", area)]
    anchor = next((find(places, x) for x in muni if find(places, x)), None)
    pts, used = [], []
    lists = re.findall(r"სოფლ\S*:\s*([^.:]*?)(?:\.|$|, ასევე|და, ასევე)", area)
    for lst in lists:
        for w in re.split(r",\s*|\s+და\s+", lst):
            p = find_ka(places, w, anchor[:2] if anchor else None)
            if p and (not anchor or km(p[:2], anchor[:2]) < 40):
                pts.append(p[:2]); used.append(w.strip())
    return r, src, area, pts, used, anchor, muni


def km(a, b):
    return 111.2 * math.hypot(a[0] - b[0], (a[1] - b[1]) * math.cos(math.radians(a[0])))


def texts():
    out = {}
    for f in sorted(RAW.glob("spec_[0-9]*.pdf")):
        with pdfplumber.open(f) as p:
            t = "\n".join((pg.extract_text() or "") for pg in p.pages)
        out[f.stem.split("_")[1]] = re.sub(r"\d+/\d+/\d+, \d+:\d+ [AP]M Print Content\n|about:blank \d+/\d+\n", "", t)
    return out


def section(t, head):
    m = re.search(r"\n\s*\d+\.\s*[^\n]*" + head + r"[^\n]*\n(.*?)(?=\n\s*\d+\.\s+[A-Z“\"]{3,}|\Z)", t, re.S | re.I)
    return re.sub(r"\s+", " ", m.group(1)) if m else ""


def coords(t):
    q = r"['’`´]?"
    m = re.search(r"(\d+)°\s*(\d+)?" + q + r"\s*(?:of\s+)?(?:the\s+)?North\w*\s+\w+\s+and\s+(\d+)°\s*(\d+)?" + q + r"\s*(?:of\s+)?(?:the\s+)?East", t) \
        or re.search(r"North\w*\s+latitude\s+(\d+)°\s*(\d+)?" + q + r"\s+and\s+the\s+East\w*\s+longitude\s+(\d+)°\s*(\d+)?", t)
    if not m or "–" in t[m.end():m.end() + 3] or "-" == t[m.start(1) + len(m.group(1)) + 1:][:1]:
        return None  # a range (e.g. the whole Kakheti zone), not a point
    return (int(m.group(1)) + int(m.group(2) or 0) / 60, int(m.group(3)) + int(m.group(4) or 0) / 60)


def villages(area):
    m = re.search(r"(?:includ\w*|covers)[^.:]{0,80}?villages?[^:]*:\s*([^.]*)|includes:\s*([^.]*)", area)
    if not m:
        return []
    s = (m.group(1) or m.group(2)).split(" disposed ")[0].split(" situated ")[0]
    s = re.sub(r"\b(?:and|village|city|administrative borders of|sowing fields|suburban zone)\b", ",", s, flags=re.I)
    return [x.strip(" ,:;") for x in re.split(r"[,:;]", s) if 2 < len(x.strip(" ,:;")) < 30]


def altitude(t):
    for m in re.finditer(r"(\d{2,4})\s*[-–]\s*(\d{2,4})\s*m[\w\-]*\s*(?:above|from)\s*(?:the\s*)?sea", t):
        lo, hi = int(m.group(1)), int(m.group(2))
        if hi > lo:
            return [lo, hi]
    m = re.search(r"(?:on|at)\s+(\d{2,4})\s*m[\w\-]*\s*above\s*(?:the\s*)?sea", t)
    return [int(m.group(1)), int(m.group(1))] if m else None


def main():
    T = texts()
    pages = {Path(p["url"]).name: p for p in json.load(open(RAW / "ge_pdo_pages.json"))}
    places = gazetteer()
    grapes = {p.stem for p in (ROOT / "data/grapes").glob("*.json")}
    by_page = {}
    for f in REG.glob("ge-*.json"):
        r = json.loads(f.read_text())
        for s in r.get("identity_sources", []):
            m = re.search(r"/En/Wine/(\d+)$", s["url"])
            if m:
                by_page[m.group(1)] = f
    to_utm = Transformer.from_crs(4326, 32638, always_xy=True).transform
    to_ll = Transformer.from_crs(32638, 4326, always_xy=True).transform
    BND.mkdir(parents=True, exist_ok=True)
    report = []
    for page, t in sorted(T.items(), key=lambda x: int(x[0])):
        f = by_page.get(page)
        if not f:
            report.append((page, "no region record"))
            continue
        r = json.loads(f.read_text())
        spec_url = "https://wine.gov.ge/En/Wine/%s" % page
        src = {"url": spec_url, "title": "National Wine Agency of Georgia: product specification of %s (Download file)" % r["name"]["translit"],
               "publisher": "National Wine Agency of Georgia", "accessed": ACC, "tier": "official"}
        area = section(t, "AREA") or section(t, "ZONE")
        var = section(t, "VARIET") or " ".join(re.findall(r"Species of “([^”]+)”", t))
        # grapes: longest names first so "saperavi budeshuri" wins over "saperavi"
        found, missing, rest = [], [], " " + n(var) + " "
        for k in sorted(VARIETY, key=len, reverse=True):
            if " " + k + " " in rest:
                (found.append(VARIETY[k]) if VARIETY[k] in grapes else missing.append(k.title()))
                rest = rest.replace(" " + k + " ", " | ")
        found = list(dict.fromkeys(found))
        if found or missing:
            r["grapes"] = {"permitted": found, "unresolved": missing,
                           "note": "Varieties named in the specification's section on vine varieties (shares and blending limits are in the text)." + (" Not linked: " + ", ".join(missing) + " (" + MISSING_WHY + ")." if missing else ""),
                           "rule_text": var[:600], "sources": [src]}
        alt = altitude(t)
        if alt:
            r.setdefault("viticulture", {})["altitude_m"] = {"value": alt, "unit": "m", "sources": [src],
                                                             "note": "Vineyard altitude range set by the specification."}
        # location
        vs = villages(area) or re.findall(r"[Vv]illage (?:of )?([A-Z][a-z]+)", area)[:1]
        c = coords(area or t)
        mm = re.search(r"([A-Z][a-z]+) [Mm]unicipality|[Mm]unicipality of ([A-Z][a-z]+)|district of ([A-Z][a-z]+)|([A-Z][a-z]+) [Rr]egion", area)
        muni = next((g for g in (mm.groups() if mm else ()) if g), None)
        muni_pt = find(places, muni) if muni else None
        words = r["name"]["translit"].split(" (")[0].split()
        name_pt = find(places, words[-1], near=c or (muni_pt[:2] if muni_pt else None)) or find(places, words[0], near=c)
        if c and name_pt and km(c, name_pt[:2]) > 25 and not muni_pt:
            name_pt = None  # a namesake elsewhere in Georgia; the stated coordinates are the better guide
        anchor = muni_pt or name_pt
        pts, used = [], []
        for v in vs:
            p = find(places, v, near=anchor[:2] if anchor else c)
            if p and (not anchor or km(p[:2], anchor[:2]) < 40):
                pts.append(p[:2]); used.append(v)
        ref = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) if pts else (name_pt or muni_pt or (None,) * 2)[:2]
        ref = ref if ref and ref[0] else None
        note, point, geom = "", None, None
        if c and ref and km(c, ref) > 25:
            note = ("The specification gives %.2f°N %.2f°E, %d km from the places it names; the point uses those places instead. " % (c[0], c[1], km(c, ref)))
            point = ref
        elif c:
            point = c
            note = "Point at the coordinates the specification states. "
        elif ref:
            point = ref
            note = ("Centroid of the villages the specification lists (%s). " % ", ".join(used)) if pts else \
                ("Point at the place the appellation is named after. " if name_pt else "Point at the municipality centre (%s). " % muni)
        if len(pts) >= 3:
            mp = MultiPoint([to_utm(lon, lat) for lat, lon in pts]).convex_hull.buffer(1500)
            geom = transform(lambda x, y, z=None: to_ll(x, y), mp)
        if not point:
            report.append((page, r["id"], "no location"))
            f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
            continue
        loc = {"boundary_file": None, "boundary_source_tier": "approx", "approx": True, "resolution": "approx",
               "centroid": [round(point[1], 5), round(point[0], 5)],
               "bbox": [round(point[1] - .02, 5), round(point[0] - .02, 5), round(point[1] + .02, 5), round(point[0] + .02, 5)],
               "sources": [src, GN_SRC],
               "boundary_note": note + "The specification describes the area in words and cadastral references, not as a map, so there is no legal outline here."}
        if geom is not None:
            fn = "boundaries/ge/%s.geojson" % r["id"]
            (ROOT / "data" / fn).write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {
                "id": r["id"], "approx": True, "method": "hull of listed villages + 1.5 km"}, "geometry": mapping(geom)}]}))
            b = geom.bounds
            loc.update({"boundary_file": fn, "bbox": [round(x, 5) for x in b],
                        "boundary_note": note + "Outline: hull of the %d villages the specification lists, widened by 1.5 km. Approximate, not the legal limit (described in words and cadastral references)." % len(pts)})
        r["location"] = loc
        miss = r.get("completeness", {}).get("missing", [])
        r.setdefault("completeness", {})["missing"] = [m for m in miss if m != "boundary"] + (["legal boundary"] if "legal boundary" not in miss else [])
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
        report.append((page, r["id"], len(found), "outline" if geom is not None else "point", note[:70], "alt", alt))
    for page in ("1031", "1032", "1033", "1034"):
        f = by_page.get(page)
        if not f or not (RAW / ("spec_ka_%s.pdf" % page)).exists():
            continue
        r, src, area, pts, used, anchor, muni = georgian(places, grapes, f, page)
        point = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) if pts else (anchor[:2] if anchor else None)
        if point:
            loc = {"boundary_file": None, "boundary_source_tier": "approx", "approx": True, "resolution": "approx",
                   "centroid": [round(point[1], 5), round(point[0], 5)],
                   "bbox": [round(point[1] - .05, 5), round(point[0] - .05, 5), round(point[1] + .05, 5), round(point[0] + .05, 5)],
                   "sources": [src, GN_SRC],
                   "boundary_note": ("Centroid of the %d villages the specification lists. " % len(pts) if pts else
                                     "Point at the centre of %s municipality, which the specification names as the area. " % ", ".join(muni))
                   + "The specification describes the area in words, not as a map, so there is no legal outline here."}
            if len(pts) >= 3:
                geom = transform(lambda x, y, z=None: to_ll(x, y), MultiPoint([to_utm(lon, lat) for lat, lon in pts]).convex_hull.buffer(1500))
                fn = "boundaries/ge/%s.geojson" % r["id"]
                (ROOT / "data" / fn).write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {
                    "id": r["id"], "approx": True, "method": "hull of listed villages + 1.5 km"}, "geometry": mapping(geom)}]}))
                loc.update({"boundary_file": fn, "bbox": [round(x, 5) for x in geom.bounds],
                            "boundary_note": "Outline: hull of the %d villages the specification lists, widened by 1.5 km. Approximate, not the legal limit (described in words)." % len(pts)})
            r["location"] = loc
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
        report.append((page, r["id"], len((r.get("grapes") or {}).get("permitted", [])), (r.get("grapes") or {}).get("unresolved"),
                       "villages %d/%s" % (len(pts), used[:4]), muni, (r.get("viticulture") or {}).get("altitude_m", {}).get("value")))
    for x in report:
        print(*x)


if __name__ == "__main__":
    main()
