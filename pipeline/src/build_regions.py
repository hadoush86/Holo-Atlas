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


UK_ISO = {"south-africa": "ZA", "switzerland": "CH", "serbia": "RS", "chile": "CL", "albania": "AL", "georgia": "GE",
          "liechtenstein": "LI", "united-kingdom": "GB", "canada": "CA", "moldova": "MD", "japan": "JP", "south-korea": "KR",
          "brazil": "BR", "ukraine": "UA"}
UK_LEVEL = {"protected-designation-of-origin-pdo": "PDO", "protected-geographical-indication-pgi": "PGI",
            "geographical-indication-gi": "GI"}


NON_GRAPE = []


def uk_records(existing_names):
    """Wine GIs in the UK register (DEFRA) for countries not covered by eAmbrosia/IPONZ (official, as protected in the UK)."""
    d = json.loads((RAW / "uk_gi_wines.json").read_text())
    recs = []
    for row in d["rows"]:
        cc = (row.get("country_of_origin") or [None])[0]
        iso = UK_ISO.get(cc)
        if not iso or iso in EXCLUDED or iso in ("CL", "GE", "CH"):  # national sources: cl_decreto464.py, ge_nwa.py, ch_blw.py
            continue
        title = re.sub(r"\s+", " ", row["title"]).strip()
        key = row["link"].rsplit("/", 1)[-1]
        if key in (CFG.get("non_grape_gis") or {}):
            NON_GRAPE.append({"register_id": "UK " + key, "title": title, "country": iso, "reason": CFG["non_grape_gis"][key],
                              "source": "https://www.gov.uk" + row["link"]})
            continue
        if (iso, title.lower()) in existing_names:
            continue  # already loaded from eAmbrosia (e.g. Brazil, Ukraine)
        # split "<native script> <Latin>" titles (e.g. Georgian) and "A / B" alternatives
        parts = [x.strip() for x in title.split(" / ")]
        m = re.match(r"^([^A-Za-z]+?)\s+([A-Za-z].*)$", parts[0])
        n = {"local": m.group(1).strip(), "translit": m.group(2).strip()} if m else {"local": parts[0]}
        if parts[1:]:
            n["alt"] = parts[1:]
        level = UK_LEVEL.get(row.get("protection_type"), row.get("protection_type"))
        src = {"url": "https://www.gov.uk" + row["link"], "title": f"UK GI register: {title}",
               "publisher": "DEFRA, UK geographical indications register (GOV.UK)", "accessed": d["accessed"], "tier": "official",
               "note": "Protected in the UK (includes third-country GIs protected under trade agreements); "
                       "the country's own national register is the primary reference."}
        status = {"registered": "registered", "applied-for": "applied"}.get(row.get("status"), "registered")
        recs.append({"id": f"{iso.lower()}-{slug(n.get('translit') or n['local'])}", "name": n, "country": iso, "parent": None,
                     "children": [],
                     "classification": {"scheme": "As protected in the UK GI register", "level": level, "eu_type": None,
                                        "register_id": "UK " + row["link"].rsplit("/", 1)[-1], "status": status,
                                        "year_created": {"value": None, "note": "National creation date to be sourced from the national register."},
                                        "governing_body": None,
                                        **({"status_note": f"UK registration {row['date_registration']}"} if row.get("date_registration") else {})},
                     "identity_sources": [src],
                     "completeness": {"phase": "index", "expert_reviewed": False,
                                      "missing": ["national register cross-check", "hierarchy", "boundary", "all content groups"]}})
    return recs


def main():
    from ar_inv import ar_records  # Argentina: INV I.G./D.O.C. list
    from cl_decreto464 import cl_records  # Chile: Decreto 464 zoning (UK register rows attached as second source)
    uk = json.loads((RAW / "uk_gi_wines.json").read_text())
    cl, unmatched = cl_records([r for r in uk["rows"] if (r.get("country_of_origin") or [None])[0] == "chile"], uk)
    if unmatched:
        sys.exit(f"Chilean UK rows not matched to Decreto 464: {unmatched}")
    from ge_nwa import ge_records  # Georgia: National Wine Agency appellation list (UK register rows attached)
    ge, unmatched = ge_records([r for r in uk["rows"] if (r.get("country_of_origin") or [None])[0] == "georgia"], uk)
    if unmatched:
        sys.exit(f"Georgian UK rows not matched to the NWA list: {unmatched}")
    from ch_blw import ch_records  # Switzerland: OFAG/BLW federal AOC directory (UK register rows attached or kept, labelled)
    ch, unmatched = ch_records([r for r in uk["rows"] if (r.get("country_of_origin") or [None])[0] == "switzerland"], uk)
    if unmatched:
        sys.exit(f"Swiss UK rows not placed: {unmatched}")
    recs = eu_records() + nz_records() + ar_records() + cl + ge + ch
    recs += uk_records({(r["country"], r["name"]["local"].lower()) for r in recs})
    (ROOT / "pipeline" / "regions_excluded_non_grape.json").write_text(json.dumps(NON_GRAPE, ensure_ascii=False, indent=1))
    seen = {}
    for r in recs:
        if r["id"] in seen:
            seen[r["id"]] += 1
            r["id"] = f"{r['id']}-{r['classification']['eu_type'] or 'gi'}".lower()
        else:
            seen[r["id"]] = 1
    for r in recs:
        note = (CFG.get("region_political_notes") or {}).get(r["id"])
        if note:
            r["political_note"] = note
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
