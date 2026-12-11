"""Argentina: Indicaciones Geográficas (I.G.) and Denominaciones de Origen Controladas (D.O.C.) recognised by the
Instituto Nacional de Vitivinicultura (INV) under Ley 25.163 and Decreto 57/2004.

Source: INV, "Listado completo de IG y DOC" (PDF, updated September 2025), linked from
https://www.argentina.gob.ar/inv/proteccion-del-origen-ig-y-doc and stored in pipeline/raw/ar_inv/.

`ar_records()` is used by build_regions.py. Run this file directly to add or refresh only the Argentine records
(ar-*.json) without rebuilding the other countries, whose region files carry later enrichment.

Hierarchy: a parent is set only where the list's "Ubicación" column names a place that is itself a recognised IG in the
same province (e.g. Agrelo -> Luján de Cuyo, Mendoza; Maipú -> Mendoza). That is geographic containment as stated by INV,
not a legal tier: Argentine law has two categories (I.G. and D.O.C.), not nested appellation levels.
"""
import json, pathlib, re, sys
import pdfplumber
from unidecode import unidecode

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline" / "raw" / "ar_inv"
PDF = RAW / "ig_doc_argentina.pdf"
URL = "https://www.argentina.gob.ar/sites/default/files/2022/04/i.g._y_d.o.c._de_la_republica_argentina.pdf"
PAGE = "https://www.argentina.gob.ar/inv/proteccion-del-origen-ig-y-doc"
ACCESSED = "2026-12-11"
# the province-level IGs whose name differs from the province name in the "Ubicación" column
PROVINCE_IG = {"Córdoba": "Córdoba Argentina", "La Rioja": "La Rioja Argentina"}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unidecode(s).lower()).strip("-")


def rows():
    out = []
    with pdfplumber.open(PDF) as p:
        for pg in p.pages:
            for t in pg.extract_tables():
                for r in t:
                    r = [re.sub(r"\s+", " ", (c or "")).strip() for c in r]
                    if r[0] and r[0] != "Denominación":
                        out.append(dict(zip(["name", "type", "where", "norm"], r)))
    return out


def ar_records():
    src = {"url": URL, "title": "Indicaciones Geográficas y Denominaciones de Origen reconocidas y protegidas de la República "
                                "Argentina (listado completo, actualizado a septiembre 2025)",
           "publisher": "Instituto Nacional de Vitivinicultura (INV), Departamento de Protección del Origen", "accessed": ACCESSED,
           "tier": "official", "note": f"Linked from {PAGE}"}
    rs = rows()
    recs = []
    for d in rs:
        names = [x.strip() for x in re.split(r"\s+o su sinónimo\s+", d["name"])]
        doc = d["type"].replace(" ", "") == "D.O.C."
        prov = d["where"].split(",")[-1].strip()
        same = [x for x in rs if re.split(r"\s+o su sinónimo\s+", x["name"])[0] == names[0]]
        base = f"ar-{slug(names[0])}"
        if len(same) > 1:  # same name in two provinces (Rivadavia, San Carlos ...) or IG + DOC (Luján de Cuyo, San Rafael)
            kinds = {x["type"] for x in same}
            base += "-doc" if doc and len(kinds) > 1 else ("" if len(kinds) > 1 else f"-{slug(prov)}")
        res = re.findall(r"(Resolución INV Nº ?C\.? ?\d+/\d+|RESOL-\d{4}-\d+-APN-INV#\w+)", d["norm"])
        year = None
        if res:
            m = re.search(r"/(\d{2,4})$", res[0]) or re.search(r"RESOL-(\d{4})", res[0])
            y = int(m.group(1)); year = y + 2000 if y < 100 else y
        # English forms given by INV itself in the comments column (e.g. "Uco Valley", "(Calchaquíes Valleys)")
        en = re.findall(r"([A-ZÁÉÍÓÚ][a-záéíóúñ]+ Valleys?)\b", d["norm"])
        rec = {"id": base, "name": {"local": names[0], **({"en": en[0]} if en else {}), **({"alt": names[1:]} if names[1:] else {})},
               "country": "AR",
               "parent": None, "children": [],
               "classification": {"scheme": "Ley 25.163 (Argentina): Indicación Geográfica / Denominación de Origen Controlada",
                                  "level": "D.O.C." if doc else "I.G.", "eu_type": None,
                                  "register_id": "INV " + (re.sub(r"^Resolución INV Nº ?", "Res. ", res[0]) if res else d['norm'][:60]), "status": "registered",
                                  "year_created": {"value": year, "unit": "year", "sources": [src],
                                                   "note": "Year of the first INV recognition resolution listed"} if year else
                                  {"value": None, "note": "No resolution year in the INV list"},
                                  "governing_body": "Instituto Nacional de Vitivinicultura (INV)",
                                  "status_note": f"Location per INV: {d['where']}. Norm: {d['norm']}"},
               "identity_sources": [src],
               "completeness": {"phase": "index", "expert_reviewed": False,
                                "missing": ["boundary (INV resolutions describe limits in text)", "permitted varieties per IG "
                                            "(INV list of varieties suitable for IG/DOC wines, RESOL-2026-3-APN-INV#MEC)",
                                            "all content groups"]},
               "_where": d["where"], "_prov": prov, "_doc": doc}
        recs.append(rec)
    # parents from the "Ubicación" column (I.G. only; a D.O.C. is a separate category)
    by_name = {}
    for r in recs:
        if not r["_doc"]:
            by_name.setdefault((r["name"]["local"], r["_prov"]), r)
    for r in recs:
        if r["_doc"]:
            continue
        parts = [x.strip() for x in r["_where"].split(",")]
        prov = parts[-1]
        if len(parts) == 2:
            p = by_name.get((parts[0], prov)) or by_name.get((re.sub(r"^Valle de ", "", parts[0]), prov))
        elif len(parts) == 1 and r["name"]["local"] not in (prov, PROVINCE_IG.get(prov)):
            p = by_name.get((PROVINCE_IG.get(prov, prov), prov))
        else:
            p = None
        if p and p is not r:
            r["parent"] = p["id"]
            p["children"].append(r["id"])
    for r in recs:
        if r["parent"]:
            r["classification"]["status_note"] += (" Parent set from the INV list's location column (geographic containment); Argentine law "
                                   "has two categories, I.G. and D.O.C., not nested legal tiers.")
        for k in ("_where", "_prov", "_doc"):
            r.pop(k)
    return recs


def write():
    out = ROOT / "data" / "regions"
    recs = ar_records()
    for f in out.glob("ar-*.json"):
        f.unlink()
    for r in recs:
        (out / f"{r['id']}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    idx = [i for i in json.loads((out / "index.json").read_text()) if i["country"] != "AR"]
    idx += [{"id": r["id"], "name": r["name"]["local"], "alt": r["name"].get("alt"), "translit": None, "country": "AR",
             "type": r["classification"]["level"], "status": "registered", "register_id": r["classification"]["register_id"]}
            for r in recs]
    (out / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=0))
    print("AR records:", len(recs), "| D.O.C.:", sum(r["classification"]["level"] == "D.O.C." for r in recs),
          "| with parent:", sum(1 for r in recs if r["parent"]))


if __name__ == "__main__":
    write()
