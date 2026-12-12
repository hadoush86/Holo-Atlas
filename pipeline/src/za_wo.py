"""South Africa: production areas defined in terms of the Wine of Origin (WO) scheme.

Source: "Production areas defined in terms of the Wine of Origin Scheme" (English/Afrikaans, February 2026), published by
Wines of South Africa (WOSA) at https://www.wosa.co.za/The-Industry/Winegrowing-Areas/Winelands-of-South-Africa
(document link "Wine of Origin production areas"), saved as pipeline/raw/za_wosa/Production_areas_Eng_Afr_Feb26.pdf.
WOSA is the industry's export body, so the schema's tier is "secondary"; the regulator's own pages (SAWIS, the Wine
Certification Authority) are unreachable from this build environment (sawis.co.za: incomplete TLS chain; wsb.org.za and
the agriculture department's sites: no connection), so this republished list is the best source available.

The list gives each unit's place in the hierarchy: overarching geographical unit (Greater Cape), geographical unit
(province), overarching region (Cape Coast), region, sub-region (Cape West Coast), district, ward. A unit may sit directly
under a higher level ("None" for the levels in between). Records:
  - names the UK register already holds keep their ids and gain the WO hierarchy and this list as a second source
  - names not in the UK register are added (za-<slug>)
  - UK names missing from the February 2026 list are kept and flagged (they may have been renamed or merged)
  - the sub-region Cape West Coast spans districts that also sit in the Coastal Region; it is recorded on each unit as a
    note, not as a parent, so every unit keeps one parent
Locations: geographical units that are provinces are drawn from Natural Earth admin-1 (public domain). Other units have no
outline: no official WO boundary data could be reached.

Run after build_regions.py: .venv/bin/python pipeline/src/za_wo.py   (then build_web as usual)
"""
import json, re, unicodedata
from collections import defaultdict
from pathlib import Path
import pdfplumber, shapefile
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline/raw/za_wosa"
REG = ROOT / "data/regions"
BND = ROOT / "data/boundaries/za"
ACC = "2026-12-12"
PDF = RAW / "Production_areas_Eng_Afr_Feb26.pdf"
SRC = {"url": "https://www.wosa.co.za/DocumentLibrary/DownloadDoc/32B8A60F-4513-476E-9CDE-D567DB3B5249",
       "title": "Production areas defined in terms of the Wine of Origin Scheme (February 2026)",
       "publisher": "Wines of South Africa (WOSA)", "accessed": ACC, "tier": "secondary",
       "note": "The scheme's official list of production areas as republished by the industry body WOSA (linked from "
               "https://www.wosa.co.za/The-Industry/Winegrowing-Areas/Winelands-of-South-Africa); the regulator's site "
               "(SAWIS / Wine Certification Authority) is unreachable from this build environment. Saved as "
               "pipeline/raw/za_wosa/Production_areas_Eng_Afr_Feb26.pdf."}
NE_SRC = {"url": "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_1_states_provinces.zip",
          "title": "Natural Earth 1:10m admin-1 states and provinces", "publisher": "Natural Earth (public domain)",
          "accessed": ACC, "tier": "secondary"}
COLS = [("overarching", 0, 160), ("region", 160, 330), ("subregion", 330, 450), ("district", 450, 595), ("ward", 595, 9999)]
LEVEL = {"gu_over": "Overarching geographical unit", "gu": "Geographical unit", "overarching": "Overarching region",
         "region": "Region", "subregion": "Sub-region", "district": "District", "ward": "Ward"}
NONE = {"none", "geen"}
GN_SRC = {"url": "https://download.geonames.org/export/dump/ZA.zip", "title": "GeoNames gazetteer, South Africa (ZA.zip)",
          "publisher": "GeoNames (CC BY 4.0)", "accessed": ACC, "tier": "secondary"}
GN_ADM1 = {"Western Cape": "11", "Northern Cape": "08", "Eastern Cape": "05", "KwaZulu-Natal": "02", "Free State": "03",
           "Limpopo": "09", "North West": "10", None: "06"}  # Lanseria (no geographical unit) lies in Gauteng
GN_OK = {"P", "T", "L", "A", "H"}  # populated places, terrain, areas, admin units, water bodies (not streams; no farms)


def gazetteer():
    g = defaultdict(list)
    for line in open(ROOT / "pipeline/raw/geonames/ZA.txt", encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        ok = (f[6] in GN_OK and f[7] not in ("STM", "STMI", "STMS")) or (f[6] == "S" and f[7] == "RSTN")
        if not ok:
            continue
        rec = (float(f[4]), float(f[5]), f[6], f[7], f[10], int(f[14] or 0), f[1])
        for nm in {f[1], f[2]}:  # primary names only: alternate names gave wrong namesakes (Goudini -> Goudiniweg)
            if nm:
                g[n(nm)].append(rec)
    return g


RANK = {"P": 0, "A": 1, "L": 2, "T": 3, "H": 4, "S": 5}


def place(g, names, adm1, near=None):
    """Namesake place in the province; with several, the most populous town. With a parent point `near` (lat, lon, class),
    it must lie within 30 km of a parent town or 80 km of a parent area."""
    for nm in names:
        c = [p for p in g.get(n(nm), []) if p[4] == adm1]
        if c:
            if near:
                c = [p for p in c if km(p[:2], near[:2]) <= (30 if near[2] == "P" else 80)]
                if not c:
                    continue
            return min(c, key=lambda p: (RANK[p[2]], -p[5]))
    return None


def km(a, b):
    import math
    return 6371 * math.acos(min(1, math.sin(math.radians(a[0])) * math.sin(math.radians(b[0])) + math.cos(math.radians(a[0])) *
                                math.cos(math.radians(b[0])) * math.cos(math.radians(b[1] - a[1]))))
PROVINCE = {"Western Cape": "Western Cape", "Northern Cape": "Northern Cape", "Eastern Cape": "Eastern Cape",
            "KwaZulu-Natal": "KwaZulu-Natal", "Free State": "Free State", "Limpopo": "Limpopo", "North West": "North West"}
# UK-register ids whose name differs from the English name in the list
UK_ALIAS = {"Central Orange River": "za-lower-orange-river-central-orange-river", "Franschhoek": "za-franschhoek-valley-franschhoek",
            "Bamboes Bay": "za-bamboesbaai-bamboo-bay", "Boesmansrivier": "za-boesmansrivier-boesmans-river",
            "Hoopsrivier": "za-hoopsrivier-hoops-river", "Vinkrivier": "za-vinkrivier-vink-river", "Sunday’s Glen": "za-sunday-s-glen",
            "Rietrivier FS": "za-rietrivier-fs", "Elandskloof": "za-elandskloof", "Simonsberg-Stellenbosh": "za-simonsberg-stellenbosch"}


def n(s):
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", s.replace("’", "'")).encode("ascii", "ignore").decode().lower()).strip()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s.replace("’", "")).encode("ascii", "ignore").decode().lower()).strip("-")


def english(s):
    """'Klein River/Kleinrivier' -> 'Klein River'; 'Franschhoek / Franschhoek Valley/...' -> 'Franschhoek'."""
    return s.split("/")[0].strip()


def parse():
    """Returns list of units: dict(name, level, parent_chain) in document order."""
    blocks, gu_over, gu = [], None, None
    with pdfplumber.open(PDF) as pdf:
        for pg in pdf.pages:
            lines = defaultdict(list)
            for w in pg.extract_words():
                lines[round(w["top"])].append(w)
            prev_top, cur = None, None
            for top in sorted(lines):
                ws = sorted(lines[top], key=lambda w: w["x0"])
                text = " ".join(w["text"] for w in ws)
                if text.startswith(("PRODUCTION AREAS", "February 20")) or "OVERARCHING REGION" in text.replace("  ", " ") and "WARD" in text:
                    prev_top = top
                    continue
                m = re.search(r"^(GREATER CAPE|NONE)\b.*\(OVERARCHING GEOGRAPHICAL UNIT\)", text)
                if m:
                    gu_over = "Greater Cape/Groter Kaap" if m.group(1) == "GREATER CAPE" else None
                    cur, prev_top = None, top
                    continue
                m = re.match(r"^\d\.\s+(?:GEOGRAPHICAL UNIT:\s*)?(.+?)(?:\s*\(GEOGRAPHICAL UNIT\))?:?$", text)
                if m:
                    g = m.group(1).strip().rstrip(":")
                    gu = None if g.upper() == "NONE" else g
                    cur, prev_top = None, top
                    continue
                cells = {}
                for name, a, b in COLS:
                    t = " ".join(w["text"] for w in ws if a <= w["x0"] < b)
                    if t:
                        cells[name] = t
                new_block = cur is None or (prev_top is not None and top - prev_top > 18)
                if new_block:
                    cur = {"gu_over": gu_over, "gu": gu, "cells": {k: v for k, v in cells.items() if k != "ward"},
                           "wards": [cells["ward"]] if "ward" in cells else []}
                    blocks.append(cur)
                else:
                    for k, v in cells.items():
                        if k == "ward":
                            if cur["wards"] and cur["wards"][-1].endswith("/"):
                                cur["wards"][-1] += v
                            else:
                                cur["wards"].append(v)
                        else:  # wrapped name of the block's region/sub-region/district
                            sep = "" if cur["cells"].get(k, "").endswith("/") else "/"
                            cur["cells"][k] = cur["cells"].get(k, "") + sep + v if k in cur["cells"] else v
                prev_top = top
    # inherit blank higher-level cells from the previous block of the same geographical unit
    last = {}
    out = []
    for b in blocks:
        key = (b["gu_over"], b["gu"])
        if last.get("key") != key:
            last = {"key": key}
        row = {}
        for k in ("overarching", "region", "subregion", "district"):
            v = b["cells"].get(k)
            if v is None:
                v = last.get(k)
            row[k] = None if v is None or n(v) in NONE else re.sub(r"\s*/\s*", "/", v).strip()
            last[k] = v if v is not None else last.get(k)
        wards = [re.sub(r"\s*/\s*", "/", w).strip() for w in b["wards"] if n(w) not in NONE]
        out.append({"gu_over": b["gu_over"], "gu": b["gu"], **row, "wards": wards})
    return out


def titlecase(s):
    out = re.sub(r"[^\s/-]+", lambda m: m.group(0).capitalize() if m.group(0).isupper() else m.group(0), s)
    return out.replace("Kwazulu-Natal", "KwaZulu-Natal")


def main():
    rows = parse()
    existing = {}
    for f in REG.glob("za-*.json"):
        r = json.loads(f.read_text())
        existing[n(r["name"]["local"])] = r["id"]
        for part in re.split(r"[/(),]", r["name"]["local"]):
            if part.strip():
                existing.setdefault(n(part), r["id"])
    units = {}   # id -> dict(name, level, parent, cape_west_coast)

    def unit(name, level, parent, cwc=False):
        name = titlecase(name) if level in ("gu_over", "gu", "overarching", "region", "subregion") else name
        en = english(name)
        uid = UK_ALIAS.get(en) or existing.get(n(en)) or existing.get(n(name)) or "za-" + slug(en)
        if uid in units:
            u = units[uid]
            if u["level"] != level or u["parent"] != parent:
                u.setdefault("also", []).append((level, parent))
            u["cwc"] = u["cwc"] or cwc
            return uid
        units[uid] = {"name": name, "en": en, "level": level, "parent": parent, "cwc": cwc}
        return uid

    for r in rows:
        p = None
        if r["gu_over"]:
            p = unit(r["gu_over"], "gu_over", None)
        if r["gu"]:
            p = unit(r["gu"], "gu", p)
        for k in ("overarching", "region"):
            if r[k]:
                p = unit(r[k], k, p)
        cwc = bool(r["subregion"])
        if r["district"]:
            seen = any(u["en"] == english(r["district"]) and u["level"] == "district" for u in units.values())
            p = unit(r["district"], "district", p, cwc and not seen)
        for w in r["wards"]:
            unit(w, "ward", p, cwc)
    # write
    ne = shapefile.Reader(str(ROOT / "pipeline/raw/ne/ne_10m_admin_1_states_provinces.shp"))
    fl = [x[0] for x in ne.fields[1:]]
    prov = {rec[fl.index("name")]: shape(sh.__geo_interface__) for sh, rec in zip(ne.shapes(), ne.records()) if rec[fl.index("iso_a2")] == "ZA"}
    BND.mkdir(parents=True, exist_ok=True)
    g = gazetteer()

    def gu_of(uid):
        while uid and units[uid]["level"] not in ("gu",):
            uid = units[uid]["parent"]
        return units[uid]["en"] if uid else None
    pts = {}
    for uid, u in units.items():  # in document order: districts come before their wards
        if u["level"] not in ("region", "district", "ward"):
            continue
        names = [p.strip() for p in u["name"].split("/") if p.strip()]
        near = pts.get(u["parent"])
        p = place(g, names, GN_ADM1.get(gu_of(uid)), near[:3] if near else None)
        if p:
            pts[uid] = p
    children = defaultdict(list)
    for uid, u in units.items():
        if u["parent"]:
            children[u["parent"]].append(uid)
    new, updated = [], []
    for uid, u in units.items():
        f = REG / (uid + ".json")
        r = json.loads(f.read_text()) if f.exists() else {
            "id": uid, "name": {"local": u["name"]}, "country": "ZA", "parent": None, "children": [], "identity_sources": [],
            "completeness": {"phase": "index", "expert_reviewed": False, "missing": ["boundary", "all content groups"]}}
        (updated if f.exists() else new).append(uid)
        if "/" in u["name"] and r["name"]["local"] != u["name"]:
            r["name"]["alt"] = sorted(set(r["name"].get("alt", []) + [p.strip() for p in u["name"].split("/") if p.strip()]) - {r["name"]["local"]})
        if not f.exists():
            r["name"] = {"local": u["en"]} | ({"alt": [p.strip() for p in u["name"].split("/")[1:] if p.strip()]} if "/" in u["name"] else {})
        r["parent"] = u["parent"]
        r["children"] = sorted(children.get(uid, []))
        uk = [s for s in r.get("identity_sources", []) if "gov.uk" in s["url"]]
        cl = r.get("classification") or {}
        note = []
        if uk:
            note.append("Also protected in the UK (" + (cl.get("status_note") or "UK register") + ").")
        if u["cwc"]:
            note.append("The list also places it in the Cape West Coast sub-region.")
        if u.get("also"):
            note.append("The list also names it at another level: " + "; ".join("%s under %s" % (LEVEL[l], p) for l, p in u["also"]) + ".")
        r["classification"] = {"scheme": "South Africa: Wine of Origin scheme (Liquor Products Act 60 of 1989)",
                               "level": "WO " + LEVEL[u["level"]].lower(), "eu_type": None,
                               "register_id": cl.get("register_id") if uk else None, "status": "registered",
                               "year_created": {"value": None, "note": "Date of demarcation not in the list; the regulator's register (SAWIS) is unreachable from this build environment."},
                               "governing_body": "Wine Certification Authority (formerly the Wine and Spirit Board), administered by SAWIS",
                               "status_note": " ".join(note) or "Listed in the February 2026 list of production areas."}
        if r["classification"]["register_id"] is None:
            del r["classification"]["register_id"]  # the WO list carries no register numbers
        r["identity_sources"] = uk + [SRC] + [s for s in r.get("identity_sources", []) if "gov.uk" not in s["url"] and "wosa" not in s["url"]]
        if u["level"] == "gu" and u["en"] in PROVINCE and PROVINCE[u["en"]] in prov:
            g = prov[PROVINCE[u["en"]]]
            fn = "boundaries/za/%s.geojson" % uid
            (ROOT / "data" / fn).write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {
                "id": uid, "approx": True, "method": "province outline (Natural Earth admin-1)"}, "geometry": mapping(g)}]}))
            c = g.representative_point()
            r["location"] = {"boundary_file": fn, "boundary_source_tier": "approx", "approx": True, "resolution": "approx",
                             "centroid": [round(c.x, 5), round(c.y, 5)], "bbox": [round(v, 5) for v in g.bounds], "sources": [SRC, NE_SRC],
                             "boundary_note": "Outline: the province of %s (Natural Earth admin-1, generalised). A WO geographical unit is the province." % u["en"]}
        elif uid in pts:
            p = pts[uid]
            r["location"] = {"boundary_file": None, "boundary_source_tier": "approx", "approx": True, "resolution": "approx",
                             "centroid": [round(p[1], 5), round(p[0], 5)],
                             "bbox": [round(p[1] - .06, 5), round(p[0] - .05, 5), round(p[1] + .06, 5), round(p[0] + .05, 5)],
                             "sources": [SRC, GN_SRC],
                             "boundary_note": "Point at the place the unit is named after (GeoNames: %s, feature %s.%s), not the WO boundary, "
                                              "which is set by the Wine Certification Authority and could not be reached." % (p[6], p[2], p[3])}
        miss = [m for m in r.get("completeness", {}).get("missing", []) if m not in ("national register cross-check", "hierarchy")]
        r.setdefault("completeness", {})["missing"] = miss
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    listed = set(units)
    unlisted = sorted(f.stem for f in REG.glob("za-*.json") if f.stem not in listed)
    for uid in unlisted:
        f = REG / (uid + ".json")
        r = json.loads(f.read_text())
        cl = r["classification"]
        if "not in the February 2026" not in (cl.get("status_note") or ""):
            cl["status_note"] = (cl.get("status_note") or "") + (" Not in the February 2026 list of WO production areas (WOSA); "
                                                                  "it may have been renamed, merged or kept for a specific use (Boberg: fortified wines).")
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    by = defaultdict(int)
    for u in units.values():
        by[u["level"]] += 1
    print("points:", len(pts), "of", sum(1 for u in units.values() if u["level"] in ("region", "district", "ward")))
    print("units:", len(units), dict(by), "| new:", len(new), "| matched UK:", len(updated), "| UK not in list:", unlisted)
    for uid, u in units.items():
        if u.get("also"):
            print("  multi:", uid, u["level"], u["parent"], u["also"])
    return units


if __name__ == "__main__":
    main()
