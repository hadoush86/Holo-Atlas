"""Build the Phase-1 region index (identity records) from official registers.

Sources loaded in Phase 1:
- EU eAmbrosia wine register (registered + applied/published), minus excluded countries.
- IPONZ New Zealand GI register (official xlsx export).
Writes data/regions/<id>.json and data/regions/index.json. Fails on any record from an excluded country.
"""
import datetime as dt
import json
import pathlib
import re
import sys

import openpyxl
import yaml
from unidecode import unidecode

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from translit import romanise  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline" / "raw"
OUT = ROOT / "data" / "regions"
CFG = yaml.safe_load((ROOT / "pipeline" / "config" / "countries.yaml").read_text())
EXCLUDED = set(CFG["excluded"]) | set(CFG["excluded_territories"])

EAMB = json.loads((RAW / "eambrosia_wine.json").read_text())
EAMB_UI = "https://ec.europa.eu/agriculture/eambrosia/geographical-indications-register/"
NZ_META = json.loads((RAW / "nz_gi_register_export.meta.json").read_text())

STATUS = {"Registered": "registered", "Applied": "applied", "Published": "published"}


def slug(s):
    s = unidecode(s).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def eamb_source(r):
    return {"url": EAMB_UI,
            "title": f"eAmbrosia {r['fileName']} — {r['protectedName']}",
            "publisher": "European Commission, DG AGRI (eAmbrosia)", "accessed": EAMB["accessed"], "tier": "official",
            "note": f"Public API record id {r['id']}"}


def ddmmyyyy(s):
    return dt.datetime.strptime(s, "%d/%m/%Y").date().isoformat() if s else None


def eu_records():
    recs, merged = [], {}
    for r in EAMB["results"]:
        st = STATUS.get(r["status"])
        if not st:
            continue  # cancelled / rejected / unknown status
        isos = [c.strip().upper() for c in (r["countryId"] or "").split(",") if c.strip()]
        isos = ["GR" if c == "EL" else c for c in isos]
        if not isos or set(isos) & EXCLUDED:
            continue
        name = r["protectedName"].strip()
        parts = [x.strip() for x in name.split(" / ")]
        latin = [x for x in parts if not re.search(r"[^\x00-\u024f\u1e00-\u1eff]", x)]
        n = {"local": parts[0]}
        if len(parts) > 1:
            n["alt"] = parts[1:]
        tr = None
        if latin and latin[0] != parts[0]:
            n["translit"] = latin[0]  # official Latin form given in the register itself
            tr = latin[0]
        elif not latin:
            tr = romanise(parts[0])
            if tr:
                n["translit"] = tr
        iso = isos[0]
        cls = {"scheme": "EU PDO/PGI (Reg. (EU) 2024/1143 & 1308/2013)", "level": r["geographicalIndicatorTypeCode"],
               "eu_type": r["geographicalIndicatorTypeCode"], "register_id": r["fileName"], "status": st,
               "year_created": {"value": None, "note": "National creation date (e.g. AOC/DOC decree) not in eAmbrosia; "
                                                        "to be sourced from the national register in Phase 4."},
               "governing_body": None}
        rec = {"id": f"{iso.lower()}-{slug(tr or parts[0])}", "name": n, "country": iso, "parent": None, "children": [],
               "classification": cls, "identity_sources": [eamb_source(r)],
               "completeness": {"phase": "index", "expert_reviewed": False,
                                "missing": ["national level (AOC/DOCG/DOC/IGT...)", "hierarchy", "boundary", "all content groups"]},
               }
        if r.get("registrationDate"):
            cls["eu_protection_date"] = ddmmyyyy(r["registrationDate"])
        if isos[1:]:
            cls["cross_border"] = isos[1:]
        key = (iso, name, cls["eu_type"])
        if key in merged:  # same GI name registered in several dossiers (e.g. Romania, one per wine category)
            m = merged[key]
            m["classification"].setdefault("other_register_ids", []).append(r["fileName"])
            m["identity_sources"].append(eamb_source(r))
            continue
        merged[key] = rec
        recs.append(rec)
    return recs


def nz_records():
    ws = openpyxl.load_workbook(RAW / "nz_gi_register_export.xlsx").active
    rows = list(ws.iter_rows(min_row=10, values_only=True))
    hdr, rows = rows[0], rows[1:]
    recs = []
    src = {"url": NZ_META["source"], "title": "New Zealand Geographical Indications Register (export)",
           "publisher": "Intellectual Property Office of New Zealand (IPONZ)", "accessed": NZ_META["accessed"],
           "tier": "official"}
    for row in rows:
        d = dict(zip(hdr, row))
        if d["Category"] not in ("New Zealand", "Enduring") or d["Type"] not in ("Wine", "Enduring"):
            continue
        if d["GI Name"] == "New Zealand":
            continue  # the country itself
        names = [x.strip() for x in d["GI Name"].split(" / ")]
        reg = d["Registered Date"]
        level = "Enduring GI (statute)" if d["Category"] == "Enduring" else "Registered GI"
        rec = {"id": f"nz-{slug(names[0])}", "name": {"local": names[0], "en": names[0], **({"alt": names[1:]} if names[1:] else {})},
               "country": "NZ", "parent": None, "children": [],
               "classification": {"scheme": "NZ Geographical Indications (Wine and Spirits) Registration Act 2006",
                                  "level": level, "eu_type": None, "register_id": f"IPONZ IP {d['IP Number']}",
                                  "status": "registered",
                                  "year_created": {"value": reg.year, "unit": "year", "sources": [src],
                                                   "note": "Year of registration under the 2006 Act"} if reg else
                                  {"value": None, "note": "No registration date in export"},
                                  "governing_body": "IPONZ (register); NZ Winegrowers (industry body)"},
               "identity_sources": [src],
               "completeness": {"phase": "index", "expert_reviewed": False,
                                "missing": ["hierarchy (derive from official boundaries in Phase 2)", "boundary", "all content groups"]},
               "_region_label": d.get("Region 1")}
        recs.append(rec)
    return recs


def main():
    recs = eu_records() + nz_records()
    seen = {}
    for r in recs:
        if r["id"] in seen:
            seen[r["id"]] += 1
            r["id"] = f"{r['id']}-{r['classification']['eu_type'] or 'gi'}".lower()
        else:
            seen[r["id"]] = 1
    ids = [r["id"] for r in recs]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        sys.exit(f"duplicate ids: {sorted(dup)[:20]}")
    bad = [r["id"] for r in recs if r["country"] in EXCLUDED]
    if bad:
        sys.exit(f"excluded-country records: {bad}")
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.json"):
        f.unlink()
    index = []
    for r in recs:
        r.pop("_region_label", None)
        (OUT / f"{r['id']}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
        index.append({"id": r["id"], "name": r["name"]["local"], "alt": r["name"].get("alt"), "translit": r["name"].get("translit"),
                      "country": r["country"], "type": r["classification"]["eu_type"] or r["classification"]["level"],
                      "status": r["classification"]["status"], "register_id": r["classification"]["register_id"]})
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=0))
    by = {}
    for i in index:
        by.setdefault(i["country"], 0)
        by[i["country"]] += 1
    print(len(index), "regions;", dict(sorted(by.items())))


if __name__ == "__main__":
    main()
