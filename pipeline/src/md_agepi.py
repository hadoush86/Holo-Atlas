"""Moldova: national register of appellations of origin (DO/DOP) and geographical indications (IG/IGP) kept by AGEPI
(State Agency on Intellectual Property), database http://www.db.agepi.md/GeogrIndications/SearchGI.aspx.

The two national bases ("Denumiri de origine" [23 records], "Indicaţii geografice" [13]) were listed with a headless browser
and saved as pipeline/raw/md_agepi/hitlist.json; the detail page of each wine entry is saved as details_<id>.txt and its
single document ("Documentul unic", amended version where one exists) as du[_mod]_<id>.pdf. The full product
specifications ("Caietul de sarcini", cs_*.pdf) were also downloaded but are not kept in git (70 MB).

Wine names in the register (class 33, protected): Romăneşti DO-1, Ciumai DO-7, Dealul Craveţ DO-14, Tigheci DO-16,
Codru IG-1, Valul lui Traian IG-3, Ştefan Vodă IG-4. Divin IG-2 (a grape brandy) and Digestiv Nistreni DO-15 (a fruit
spirit) are not wine. Taraclia, Aligote de Taraclia, Chardonnay de Taraclia (refused) and Mereni (withdrawn) were never
protected.

The six names already loaded from the UK register keep their ids and gain the national register as their primary
source. Tigheci (registered 13.04.2026, not yet in the UK register) is added, under Valul lui Traian, which its
specification names as its parent region.

Each record gets:
  - classification from the national register (number, dates, DO/IG)
  - grapes.permitted from the single document's variety list, linked to VIVC (names resolved with the VIVC name search;
    "Traminer roz/roze/rosé" is left unresolved because VIVC gives it as a synonym of two varieties)
  - location, all flagged approx:
      * IGP named by districts (Ştefan Vodă, Valul lui Traian): union of those districts (Natural Earth admin-1, public domain)
      * DO named by villages: hull of the villages (GeoNames, CC BY 4.0) widened by 1.5 km; with fewer than 3, their centroid
      * Codru, named by its 15 wine centres: hull of those centres widened by 5 km
  - topography.alt_min_m/alt_max_m where the single document states the vineyard altitude

Run after build_regions.py and build_grapes.py, then run build_grapes.py again (back-links) and build_web as usual:
  .venv/bin/python pipeline/src/md_agepi.py
"""
import json, re, unicodedata
from pathlib import Path
import shapefile, shapely.ops, warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
from shapely.geometry import MultiPoint, shape, mapping
from shapely.ops import transform, unary_union
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline/raw/md_agepi"
REG = ROOT / "data/regions"
BND = ROOT / "data/boundaries/md"
ACC = "2026-12-11"
DB = "http://www.db.agepi.md/GeogrIndications/SearchGI.aspx"
GN_SRC = {"url": "https://download.geonames.org/export/dump/MD.zip", "title": "GeoNames gazetteer, Moldova (MD.zip)",
          "publisher": "GeoNames (CC BY 4.0)", "accessed": ACC, "tier": "secondary"}
NE_SRC = {"url": "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_1_states_provinces.zip",
          "title": "Natural Earth 1:10m admin-1 states and provinces", "publisher": "Natural Earth (public domain)",
          "accessed": ACC, "tier": "secondary"}

# register entries: AGEPI detail id -> our region id, and how the area is given
ENTRIES = {
    "1": {"id": "md-romanesti", "villages": ["Romăneşti", "Rădeni"], "district": "Străşeni", "du": "du_1"},
    "7": {"id": "md-ciumai", "villages": ["Vinogradovca", "Ciumai", "Chirilovca", "Mirnoe"], "district": "Taraclia", "du": None},
    "3838": {"id": "md-dealul-cravet", "villages": ["Budăi", "Crăsnăşeni"], "district": "Teleneşti", "du": "du_3838"},
    "6049": {"id": "md-tigheci", "villages": "list", "district": None, "du": "du_6049", "parent": "md-valul-lui-traian"},
    "3211": {"id": "md-codru", "centres": ["Hînceşti", "Răzeni", "Ialoveni", "Bulboaca", "Chişinău", "Romăneşti", "Nisporeni",
                                             "Călăraşi", "Orhei", "Teleneşti", "Dubăsari", "Tiraspol", "Făleşti", "Bălţi", "Raşcov"],
             "du": "du_3211"},
    "3212": {"id": "md-valul-lui-traian", "districts": ["Leova District", "Cantemir District", "Cahul District",
                                                         "Comrat Autonomous Territory", "Taraclia District"], "du": "du_mod_3212",
             "district_note": "Comrat, Ceadîr-Lunga and Vulcăneşti, named in the register, make up the Gagauzia autonomous territory (Natural Earth: \"Comrat Autonomous Territory\")."},
    "3210": {"id": "md-stefan-voda", "districts": ["Ștefan Vodă District", "Causeni District", "Cimişlia District",
                                                    "Basarabeasca District"], "du": "du_mod_3210"},
}

# variety names as the single documents write them -> VIVC id (resolved with the VIVC cultivar-name search, which matches
# prime names and synonyms; where a synonym also belongs to another variety the variety the name normally means is used)
VARIETY = {
    "albarino": 15689, "aligote": 312, "alb de onitcani": 14020, "chardonnay": 2455, "feteasca alba": 4119,
    "feteasca regala": 4121, "floricica": 15522, "muscat ottonel": 8243, "pinot gris": 9275, "riesling de rhin": 10077,
    "riton": 13992, "sauvignon": 10790, "viorica": 13108, "ancelotta": 447, "cabernet sauvignon": 1929, "carmenere": 2109,
    "copceac": 6397, "feteasca neagra": 4120, "malbec": 2889, "merlot": 7657, "novac": 16933, "pinot noir": 9279,
    "rara neagra": 843, "saperavi": 10708, "syrah": 11748, "sirah": 11748, "tempranilo": 12350, "pinot blanc": 9272,
    "pinot alb": 9272, "rcatiteli": 10116, "rkatiteli": 10116, "viognier": 13106, "legenda": 23157, "cabernet franc": 1927,
    "montepulciano": 7949, "pinot meunier": 9278, "pinot mener": 9278, "gammay freaux": 4382, "gamay freaux": 4382,
    "bianca": 1321, "chenin blanc": 2527, "glera": 9741, "hibernal": 4711, "kerner": 6123, "luminita": 7575,
    "muscat frontignan": 8193, "muscat de ialoveni": 14028, "muller turgau": 8141, "pervenet magaracea": 9194,
    "silvaner": 11805, "solaris": 20340, "suholimanski belii": 12046, "suholimanski belii": 12046, "tocai friulano": 12543,
    "ugni blanc": 12628, "codrinski": 6335, "pervomaiski": 9196,
    "traminer roz": None, "traminer roze": None, "traminer rose": None,
}
AMBIGUOUS = {"traminer roz": "Traminer roz", "traminer roze": "Traminer roze", "traminer rose": "Traminer rosé"}
AMBIG_WHY = "VIVC gives \"Traminer rosé\" as a synonym of both Gewürztraminer and Savagnin Rose"


def n(s):
    s = unicodedata.normalize("NFKD", s.replace("ţ", "t").replace("ț", "t").replace("ş", "s").replace("ș", "s"))
    return re.sub(r"[^a-z0-9]+", " ", s.encode("ascii", "ignore").decode().lower()).strip()


def gazetteer():
    places = {}
    for line in open(ROOT / "pipeline/raw/geonames/MD.txt", encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if f[6] != "P":
            continue
        rec = (float(f[4]), float(f[5]), f[10], int(f[14] or 0))
        for nm in {f[1], f[2], *f[3].split(",")}:
            if nm and re.search(r"[A-Za-z]", nm):
                places.setdefault(n(nm), []).append(rec)
    return places


ADM1 = {"Străşeni": "89", "Taraclia": "90", "Teleneşti": "91", "Leova": "79", "Cantemir": "65"}


def find(places, name, adm=None):
    c = places.get(n(name), [])
    if adm:
        c = [p for p in c if p[2] in adm] or []
    return max(c, key=lambda p: p[3]) if c else None


def read_du(stem):
    import subprocess
    return subprocess.run(["pdftotext", "-layout", str(RAW / (stem + ".pdf")), "-"], capture_output=True, text=True).stdout


def varieties(t):
    """Variety names from the single document's variety section(s)."""
    m = re.search(r"(Soiuri albe:|Soiurile de struguri care pot fi folosite|Soiuri la producerea vinurilor:|"
                  r"Soiurile de struguri din care sunt produse|Vinul cu DOP „Romăneşti\" roşu sec este produs din soiurile)(.*?)"
                  r"(\n\s*(?:VI\.|5\.2\.|Vinurile trebuie|Producţia maximă)|\.\s*Parcelele|La fabricarea vinurilor spumante de calitate de tip aromat)", t, re.S)
    if not m:
        return "", [], []
    body = m.group(1) + m.group(2)
    # Valul lui Traian lists further categories (sparkling, liqueur) after the first block: include them
    extra = re.search(r"Soiuri la producerea vinurilor spumante.*?(?:\n\s*\n\s*\n|VI\.)", t, re.S)
    full = body + (" " + extra.group(0) if extra and "Soiuri la producerea vinurilor:" in body else "")
    rest = " " + n(re.sub(r"-\s*\n\s*", "", full)) + " "
    found, missing = [], []
    for k in sorted(VARIETY, key=len, reverse=True):
        if " " + k + " " in rest:
            (missing.append(AMBIGUOUS[k]) if VARIETY[k] is None else found.append(VARIETY[k]))
            rest = rest.replace(" " + k + " ", " | ")
    return re.sub(r"\s+", " ", body).strip(), list(dict.fromkeys(found)), list(dict.fromkeys(missing))


def altitude(t):
    m = re.search(r"amplasate la altitudinea de (\d{2,3})\s*[-–]\s*(\d{2,3}) m", t)
    if m:
        return [int(m.group(1)), int(m.group(2))], "Vineyard altitude stated in the single document."
    m = re.search(r"înălţimea medie a plantaţiilor de vii este de (\d{2,3})\s*-\s*(\d{2,3}) m", t)
    if m:
        return [int(m.group(1)), int(m.group(2))], "Mean vineyard altitude stated in the single document."
    m = re.search(r"cu\s+[îi]n[ăa]l[ţț]imea\s+de\s+(\d{2,3})\s*-\s*(\d{2,3})\s*m", t)
    if m:
        return [int(m.group(1)), int(m.group(2))], "Altitude of the area stated in the single document."
    return None, None


def detail(pid):
    t = (RAW / ("details_%s.txt" % pid)).read_text()
    g = lambda k: (re.search(k + r"\t([^\n]*)", t) or [None, None])[1]
    area = re.search(r"Aria geografică delimitată\t(?:Locul producerii: )?(.*?)\n(?:Referințe|Protecţia|\d\d\.\d\d\.\d{4}\t)", t, re.S)
    name = re.search(r"Denumirea (DO|IG)\s*\n(.*?)\n", t)
    return {"url": t.split("\n", 1)[0], "reg_no": g("Numarul de ordine al inregistrarii"), "reg_date": g("Data înregistrării"),
            "filed": g("Data de depozit"), "kind": name.group(1), "name": name.group(2).strip(),
            "product": g("Clasa/Produsul"), "area": area.group(1).strip() if area else None, "text": t}


def tigheci_villages(area):
    out = []
    for raion, part in re.findall(r"Raionul (Leova|Cantemir): (.*?)(?:;|\.)\s*(?=Raionul|$)", area, re.S):
        part = re.sub(r"ora[sş]e?: |sate: |or\. ", "", part.replace("largara", "Iargara"))  # "largara": Iargara in the PDF text
        for v in re.split(r"[,;]", part):
            v = re.sub(r"\(comuna (\w+)\)", "", v).strip(" .;\n")
            if v:
                out.append((v, raion))
    return out


def hull(pts_ll, buf_m, to_utm, to_ll):
    g = MultiPoint([to_utm(lon, lat) for lat, lon in pts_ll]).convex_hull.buffer(buf_m)
    return shapely.ops.transform(lambda x, y, z=None: to_ll(x, y), g)


def write_boundary(rid, geom, method):
    BND.mkdir(parents=True, exist_ok=True)
    fn = "boundaries/md/%s.geojson" % rid
    (ROOT / "data" / fn).write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {
        "id": rid, "approx": True, "method": method}, "geometry": mapping(geom)}]}))
    return fn


def main():
    places = gazetteer()
    vivc2gid = {}
    for f in (ROOT / "data/grapes").glob("*.json"):
        d = json.loads(f.read_text())
        if isinstance(d, dict) and d.get("vivc"):
            vivc2gid[int(d["vivc"])] = d["id"]
    ne = shapefile.Reader(str(ROOT / "pipeline/raw/ne/ne_10m_admin_1_states_provinces.shp"))
    fl = [x[0] for x in ne.fields[1:]]
    districts = {rec[fl.index("name")] + " " + rec[fl.index("type_en")]: shape(sh.__geo_interface__) for sh, rec in zip(ne.shapes(), ne.records())
                 if rec[fl.index("iso_a2")] == "MD"}
    to_utm = Transformer.from_crs(4326, 32635, always_xy=True).transform
    to_ll = Transformer.from_crs(32635, 4326, always_xy=True).transform
    hit = json.loads((RAW / "hitlist.json").read_text())
    report = []
    for pid, e in ENTRIES.items():
        d = detail(pid)
        reg_src = {"url": d["url"], "title": "AGEPI national register of %s: %s (%s)" % (
            "appellations of origin" if d["kind"] == "DO" else "geographical indications", d["name"], d["reg_no"]),
            "publisher": "AGEPI, State Agency on Intellectual Property of the Republic of Moldova", "accessed": ACC, "tier": "official",
            "note": "Register database %s. Detail page saved as pipeline/raw/md_agepi/details_%s.txt." % (DB, pid)}
        du_src = dict(reg_src, title="AGEPI: single document (Documentul unic) for %s" % d["name"],
                      url=d["url"], note="Linked from the register detail page (\"Documentul unic\"); saved as pipeline/raw/md_agepi/%s.pdf." % e["du"]) if e["du"] else None
        f = REG / (e["id"] + ".json")
        r = json.loads(f.read_text()) if f.exists() else {
            "id": e["id"], "name": {"local": d["name"]}, "country": "MD", "parent": None, "children": [],
            "identity_sources": [], "completeness": {"phase": "index", "expert_reviewed": False, "missing": ["all content groups", "legal boundary"]}}
        y = int(d["reg_date"][-4:])
        uk = [s for s in r.get("identity_sources", []) if "gov.uk" in s["url"]]
        r["classification"] = {
            "scheme": "Republic of Moldova: national register of %s (Law 66/2008 on the protection of geographical indications, appellations of origin and traditional specialities)"
                      % ("appellations of origin (DOP)" if d["kind"] == "DO" else "geographical indications (IGP)"),
            "level": "DOP (denumire de origine protejată)" if d["kind"] == "DO" else "IGP (indicaţie geografică protejată)",
            "eu_type": None, "register_id": "AGEPI %s" % d["reg_no"], "status": "registered",
            "year_created": {"value": y, "unit": "year", "sources": [reg_src], "note": "Year of national registration (%s)." % d["reg_date"]},
            "governing_body": "AGEPI (register); National Office of Vine and Wine (ONVV)",
            "status_note": "Registered %s (filed %s). Product: %s" % (d["reg_date"], d["filed"], (d["product"] or "").strip())
                           + (" Also protected in the UK (see second source)." if uk else "")}
        r["identity_sources"] = [reg_src] + [s for s in r.get("identity_sources", []) if "agepi" not in s["url"]]
        if e.get("parent"):
            r["parent"] = e["parent"]
            p = json.loads((REG / (e["parent"] + ".json")).read_text())
            if e["id"] not in p["children"]:
                p["children"].append(e["id"])
                (REG / (e["parent"] + ".json")).write_text(json.dumps(p, ensure_ascii=False, indent=1))
        # grapes
        t = read_du(e["du"]) if e["du"] else ""
        if t:
            rule, found, missing = varieties(t)
            gids = [vivc2gid[v] for v in found if v in vivc2gid]
            nolink = [v for v in found if v not in vivc2gid]
            r["grapes"] = {"permitted": gids, "unresolved": missing,
                           "note": "Varieties named in the single document (amended version where one exists)."
                                   + (" Not linked: %s (%s)." % (", ".join(missing), AMBIG_WHY) if missing else ""),
                           "rule_text": rule[:900], "sources": [du_src]}
            if nolink:
                report.append((e["id"], "VIVC ids without grape record", nolink))
            alt, anote = altitude(t)
            if alt:
                r["topography"] = {"alt_min_m": alt[0], "alt_max_m": alt[1], "sources": [du_src], "note": anote}
        # location
        geom, pts, used, note = None, [], [], ""
        if "districts" in e:
            geom = unary_union([districts[x] for x in e["districts"]])
            fn = write_boundary(e["id"], geom, "union of the districts the register names (Natural Earth admin-1)")
            note = ("Outline: the districts the register names (%s), from Natural Earth admin-1. %s"
                    "Approximate: the register defines the area as the localities of these districts set by Ministry order 105/2011, and the district lines are generalised."
                    % (", ".join(x.replace(" District", "") for x in e["districts"]), e.get("district_note", "") + " " if e.get("district_note") else ""))
            if e["id"] == "md-stefan-voda":
                note += " The register gives 10,000 ha, far less than these four districts, so the outline is the containing districts, not the legal area."
            srcs = [reg_src, NE_SRC]
        else:
            if e.get("villages") == "list":
                vs = tigheci_villages(d["area"])
                for v, raion in vs:
                    p = find(places, v, {"79", "65"})  # GeoNames files some border villages under the other district
                    (pts.append(p[:2]), used.append(v)) if p else report.append((e["id"], "village not found", v))
            elif "villages" in e:
                adm = {ADM1[e["district"]]} | ({"51"} if e["district"] == "Taraclia" else set())  # Chirilovca is filed under Gagauzia
                for v in e["villages"]:
                    p = find(places, v, adm)
                    (pts.append(p[:2]), used.append(v)) if p else report.append((e["id"], "village not found", v))
            else:
                for v in e["centres"]:
                    p = find(places, v)
                    (pts.append(p[:2]), used.append(v)) if p else report.append((e["id"], "centre not found", v))
            srcs = [reg_src, GN_SRC]
            if len(pts) >= 3:
                buf = 5000 if "centres" in e else 1500
                geom = hull(pts, buf, to_utm, to_ll)
                what = "wine centres" if "centres" in e else "localities"
                fn = write_boundary(e["id"], geom, "hull of listed %s + %.1f km" % (what, buf / 1000))
                note = ("Outline: hull of the %d %s the register lists, widened by %g km. Approximate, not the legal limit (the register describes the area in words)."
                        % (len(pts), what, buf / 1000))
                if "centres" in e:
                    note += " Codru covers the Centre, South-East and North wine regions; its legal map is an annex to the specification."
        if geom is not None:
            c = geom.representative_point() if "districts" in e else geom.centroid
            loc = {"boundary_file": fn, "boundary_source_tier": "approx", "approx": True, "resolution": "approx",
                   "centroid": [round(c.x, 5), round(c.y, 5)], "bbox": [round(v, 5) for v in geom.bounds],
                   "sources": srcs, "boundary_note": note}
        elif pts:
            lat, lon = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
            loc = {"boundary_file": None, "boundary_source_tier": "approx", "approx": True, "resolution": "approx",
                   "centroid": [round(lon, 5), round(lat, 5)], "bbox": [round(lon - .04, 5), round(lat - .03, 5), round(lon + .04, 5), round(lat + .03, 5)],
                   "sources": srcs, "boundary_note": "Point: centroid of the villages the register names (%s). The register describes the area in words, not as a map." % ", ".join(used)}
        else:
            loc = None
        if loc:
            r["location"] = loc
        miss = r.get("completeness", {}).get("missing", [])
        r.setdefault("completeness", {})["missing"] = [m for m in miss if m not in ("boundary", "national register cross-check", "hierarchy")] + \
            (["legal boundary"] if "legal boundary" not in miss else [])
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
        report.append((e["id"], d["reg_no"], d["reg_date"], len((r.get("grapes") or {}).get("permitted", [])),
                       (r.get("grapes") or {}).get("unresolved"), "outline" if geom is not None else ("point" if loc else "none"),
                       "pts %d" % len(pts), [(r.get("topography") or {}).get(k) for k in ("alt_min_m", "alt_max_m")]))
    for x in report:
        print(*x)


if __name__ == "__main__":
    main()
