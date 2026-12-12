"""Build data/countries.json and pipeline/coverage_report.md from OIV statistics + the project brief.

Coverage target = every country with a positive OIV value for wine production or vineyard surface area
(1995-2025), united with the brief's minimum list. Only the USA, Spain, Australia and Israel may be excluded.
Exit code 1 if any required country is missing (used by the build).
"""
import json
import pathlib
import sys
import time

import openpyxl
import shapefile
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
PIPE = ROOT / "pipeline"
RAW = PIPE / "raw"
DATA = ROOT / "data"
CFG = yaml.safe_load((PIPE / "config" / "countries.yaml").read_text())
OIV_META = json.loads((RAW / "oiv_wine_vineyard.meta.json").read_text())
WD_NAMES = json.loads((RAW / "wikidata_country_names.json").read_text())
EAMB = json.loads((RAW / "eambrosia_wine.json").read_text())

OIV_SRC = {"url": OIV_META["source"], "title": "OIV Statistical Database (wine production, vineyard surface area)",
           "publisher": "International Organisation of Vine and Wine (OIV)", "accessed": OIV_META["accessed"],
           "tier": "official"}
WD_SRC = {"url": "https://www.wikidata.org/wiki/Property:P1705", "title": "Wikidata native label (P1705) by ISO 3166-1 code",
          "publisher": "Wikidata", "accessed": WD_NAMES["accessed"], "tier": "secondary",
          "note": "Used only for the endonym display name"}
EAMB_SRC = {"url": "https://ec.europa.eu/agriculture/eambrosia/geographical-indications-register/",
            "title": "eAmbrosia - EU geographical indications register (wine)", "publisher": "European Commission, DG AGRI",
            "accessed": EAMB["accessed"], "tier": "official"}
EU = {"AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT",
      "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE"}
EUROPE = set(CFG["brief_minimum"]["europe"])


def ne_names():
    r = shapefile.Reader(str(RAW / "ne" / "ne_10m_admin_0_countries.shp"))
    m = {}
    for rec in r.records():
        d = rec.as_dict()
        iso = d["ISO_A2_EH"] if d["ISO_A2_EH"] not in ("-99", None) else d["ISO_A2"]
        if iso in ("-99", None):
            continue
        for k in ("NAME", "NAME_LONG", "ADMIN", "NAME_SORT", "FORMAL_EN"):
            if d.get(k):
                m.setdefault(d[k].lower(), iso)
    for iso, v in WD_NAMES["countries"].items():
        m.setdefault(v["en"].lower(), iso)
    return m


def ne_short():
    r = shapefile.Reader(str(RAW / "ne" / "ne_10m_admin_0_countries.shp"))
    out = {}
    for rec in r.records():
        d = rec.as_dict()
        iso = d["ISO_A2_EH"] if d["ISO_A2_EH"] not in ("-99", None) else d["ISO_A2"]
        if iso not in ("-99", None):
            out.setdefault(iso, d["NAME_LONG"])
    return out


NE_SHORT = ne_short()


def read_oiv():
    ws = openpyxl.load_workbook(RAW / "oiv_wine_vineyard.xlsx").active
    rows = list(ws.iter_rows(min_row=4, values_only=True))
    names = ne_names()
    by_iso, unmatched, aggregates, empty_names = {}, [], set(), []
    allnames = sorted({r[1] for r in rows})
    for n in allnames:
        if n in CFG["oiv_name_map"]:
            iso = CFG["oiv_name_map"][n]
        else:
            iso = names.get(n.lower())
        if iso is None:
            if n in CFG["oiv_aggregates"]:
                aggregates.add(n)
            else:
                unmatched.append(n)
            continue
        by_iso.setdefault(iso, {"oiv_name": n, "wine": {}, "vine": {}})
    for cont, n, prod, var, year, unit, q, flag in rows:
        iso = CFG["oiv_name_map"].get(n, names.get(n.lower())) if n not in CFG["oiv_name_map"] else CFG["oiv_name_map"][n]
        if iso is None or q is None or q <= 0:
            continue
        key = "wine" if prod == "Wine" else "vine"
        by_iso[iso][key][int(year)] = float(q)
    for iso, v in by_iso.items():
        if not v["wine"] and not v["vine"]:
            empty_names.append(v["oiv_name"])
    if unmatched:
        sys.exit(f"Unmapped OIV names: {unmatched}")
    return by_iso, aggregates, sorted(empty_names)


def latest(d, unit):
    if not d:
        return {"value": None, "note": "No positive value in the OIV database 1995-2025"}
    y = max(d)
    return {"value": d[y], "unit": unit, "year": y, "sources": [OIV_SRC]}


def endonym(iso):
    v = WD_NAMES["countries"].get(iso)
    if not v:
        return None, None
    labels = v["official_labels"]
    order = CFG.get("name_language_order", {}).get(iso)
    if order:
        labels = sorted([x for x in labels if x["lang"] in order], key=lambda x: order.index(x["lang"]))
    names = []
    for x in labels:
        if x["name"] not in names:
            names.append(x["name"])
    if len(names) > (4 if order else 3):
        sys.exit(f"{iso}: {len(names)} official-language names; add name_language_order")
    return (" / ".join(names) if names else v["en"]), NE_SHORT.get(iso, v["en"])


def main():
    oiv, aggregates, oiv_empty = read_oiv()
    excluded = set(CFG["excluded"]) | set(CFG["excluded_territories"])
    brief = {iso for lst in CFG["brief_minimum"].values() for iso in lst}
    oiv_positive = {iso for iso, v in oiv.items() if v["wine"] or v["vine"]}
    target = (brief | oiv_positive) - excluded
    uk_count = {}
    uk_f = RAW / "uk_gi_wines.json"
    if uk_f.exists():
        iso_of = {"south-africa": "ZA", "switzerland": "CH", "serbia": "RS", "chile": "CL", "albania": "AL", "georgia": "GE",
                  "liechtenstein": "LI", "united-kingdom": "GB", "canada": "CA", "moldova": "MD", "japan": "JP", "south-korea": "KR"}
        for row in json.loads(uk_f.read_text())["rows"]:
            iso = iso_of.get((row.get("country_of_origin") or [None])[0])
            if row["link"].rsplit("/", 1)[-1] in (CFG.get("non_grape_gis") or {}):
                continue  # not grape wine (see non_grape_gis)
            if iso:
                uk_count[iso] = uk_count.get(iso, 0) + 1
    eamb_count = {}
    for r in EAMB["results"]:
        if r["status"] == "Registered":
            for c in (r["countryId"] or "").split(","):
                eamb_count[c.strip().upper()] = eamb_count.get(c.strip().upper(), 0) + 1
    countries = []
    for iso in sorted(target):
        o = oiv.get(iso, {"oiv_name": None, "wine": {}, "vine": {}})
        local, en = endonym(iso)
        ov = CFG.get("local_name_overrides", {}).get(iso)
        if local is None:
            sys.exit(f"No name for {iso}")
        recent_wine = any(y >= 2015 for y in o["wine"])
        if iso in CFG["historical_wine_only"]:
            status, note = "historical_wine", CFG["historical_wine_only"][iso]
        elif o["wine"]:
            status = "wine"
            note = None if recent_wine else f"OIV wine production last recorded {max(o['wine'])}"
        elif iso in CFG.get("producer_evidence", {}):
            ev = CFG["producer_evidence"][iso]
            status = "wine"
            note = ("OIV records no wine production. Grape wine is made today by named producers: " + ev["producers"]
                    + ". Confirmed from news, tourism and producer pages (secondary sources); no official statistics.")
        elif iso in brief:
            status, note = "wine_unverified", "Named in the brief as wine-producing; OIV records no wine production. National source to be attached in Phase 4."
        else:
            status, note = "viticulture_only", "OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes)."
        reg = CFG["registers"]
        if iso in EU and not eamb_count.get(iso):
            rr = {"status": "none_exists", "registers": [reg["EU"]],
                  "note": "Checked: no wine PDO/PGI registered for this member state in eAmbrosia."}
        elif iso in EU or (iso == "GB" and eamb_count.get(iso)):
            rr = {"status": "official_loaded" if iso in EU else "official_partial", "registers": [reg["EU"]]}
            if iso in reg["pending"]:
                rr["note"] = reg["pending"][iso]
        elif iso == "NZ":
            rr = {"status": "official_loaded", "registers": [reg[iso]]}
        elif iso == "CL":
            rr = {"status": "official_loaded", "registers": ["Decreto 464 de 1994 (zonificación vitícola), consolidated text "
                  "14-JUL-2026, LeyChile idNorma 13601"],
                  "note": "6 wine regions, subregions, zones and areas, the Rapa Nui area and the special DO Secano Interior; "
                          "the 61 Chilean GIs in the UK register are attached to their decree units."}
        elif iso == "AR":
            rr = {"status": "official_loaded", "registers": ["INV (Instituto Nacional de Vitivinicultura): Listado completo de IG y DOC, "
                  "actualizado a septiembre 2025 - https://www.argentina.gob.ar/inv/proteccion-del-origen-ig-y-doc"],
                  "note": "119 I.G. and 2 D.O.C. (Luján de Cuyo, San Rafael) under Ley 25.163. Boundaries and per-IG varieties pending."}
        elif iso == "CH":
            rr = {"status": "official_loaded", "registers": ["OFAG/BLW: Répertoire suisse des appellations d'origine contrôlée (AOC), "
                  "situation au 1er janvier 2026 (Art. 25 Ordonnance sur le vin, RS 916.140)"],
                  "note": "63 AOCs (cantonal, regional, local). 32 further names protected in the UK (Neuchâtel commune designations, "
                          "traditional names such as Fendant or Dôle) are kept and labelled as not separate AOCs. Boundaries pending."}
        elif iso == "GE":
            rr = {"status": "official_loaded", "registers": ["National Wine Agency of Georgia: Protected Designations of Origin "
                  "(appellations of origin registered by Sakpatenti) - https://wine.gov.ge/En/Wine"],
                  "note": "33 appellations of origin (Sakpatenti Nos. 1-5, 787-799, 975-987, 989-990; No. 988 is not on the list). "
                          "The 18 also protected in the UK are attached to their entries. Locations are approximate "
                          "(village hulls or points from the product specifications)."}
        elif iso == "BR":
            rr = {"status": "official_loaded", "registers": ["INPI registered geographical indications (technical sheets) - "
                  "https://www.gov.br/inpi/pt-br/servicos/indicacoes-geograficas/fichas-tecnicas-de-indicacoes-geograficas"],
                  "note": "13 wine geographical indications (10 IP, 3 DO), found by reading all 173 INPI technical sheets. Outlines from "
                          "IBGE municipal and district limits; authorised varieties from each Caderno de Especificações Técnicas."}
        elif iso == "MD":
            rr = {"status": "official_loaded", "registers": ["AGEPI national register of appellations of origin and geographical "
                  "indications - http://www.db.agepi.md/GeogrIndications/SearchGI.aspx"],
                  "note": "7 wine names: DOP Romăneşti, Ciumai, Dealul Craveţ, Tigheci; IGP Codru, Valul lui Traian, Ştefan Vodă "
                          "(Divin IGP is a brandy). Grapes from the single documents; locations approximate."}
        elif iso == "ZA":
            rr = {"status": "official_partial", "registers": ["Production areas defined in terms of the Wine of Origin Scheme "
                  "(Liquor Products Act 60 of 1989), February 2026 - published by Wines of South Africa (WOSA): "
                  "https://www.wosa.co.za/The-Industry/Winegrowing-Areas/Winelands-of-South-Africa",
                  "UK GI register (DEFRA), wine GIs protected in the UK"],
                  "note": "Full Wine of Origin hierarchy: Greater Cape, 7 geographical units, Cape Coast, 6 regions, 32 districts and "
                          "102 wards. Taken from the list as published by WOSA (a trade body, so labelled secondary): the "
                          "official SAWIS site (sawis.co.za) is blocked from this environment. No official WO boundaries were "
                          "reachable; units show a point at their namesake place (GeoNames) or the province outline, both approximate."}
        elif iso == "TR":
            rr = {"status": "official_loaded", "registers": ["TÜRKPATENT geographical indications register - https://ci.turkpatent.gov.tr/cografi-isaretler"],
                  "note": "One Turkish wine geographical indication is registered: Avşa Adakarası Şarabı (mahreç işareti No 1735, 2025). "
                          "The register's other wine names are foreign (Bordeaux, Douro, Champagne); its many grape GIs are table or "
                          "drying grapes. Turkey's wider wine-growing areas (Thrace, the Aegean, Anatolia) have no legal definition."}
        elif iso in CFG.get("no_appellation_law", {}):
            rr = {"status": "none_exists", "note": CFG["no_appellation_law"][iso]}
        elif status == "viticulture_only":
            rr = {"status": "none_exists", "note": "No wine appellation system: OIV records no wine production."}
        else:
            rr = {"status": "pending", "note": reg["pending"].get(iso, reg["pending"]["*"])}
            if uk_count.get(iso):
                rr = {"status": "official_partial", "registers": ["UK GI register (DEFRA), wine GIs protected in the UK"],
                      "note": f"{uk_count[iso]} wine GIs as protected in the UK (trade agreements). " + reg["pending"].get(iso, reg["pending"]["*"])}
            if eamb_count.get(iso):
                rr["status"] = "official_partial"
                rr["registers"] = [reg["EU"]]
                rr["note"] += f" (eAmbrosia already lists {eamb_count[iso]} of its wine GIs protected in the EU)"
        rec = {
            "id": iso.lower(), "iso2": iso, "name": {"local": ov["local"] if ov else local, "en": en},
            "status": status,
            "world": "old" if (iso in EUROPE or iso in CFG["old_world_extra"]) else "new",
            "oiv": {"listed": bool(o["oiv_name"]), **({"oiv_name": o["oiv_name"]} if o["oiv_name"] else {}),
                    "wine_production_khl": latest(o["wine"], "1000 hl"),
                    "vineyard_area_ha": latest(o["vine"], "ha")},
            "region_register": rr,
            "sources": [OIV_SRC, WD_SRC] + ([EAMB_SRC] if eamb_count.get(iso) else [])
                       + ([dict(ov["source"], accessed=time.strftime("%Y-%m-%d"))] if ov else [])
                       + [{"url": u, "title": f"Producer evidence: {CFG['producer_evidence'][iso]['producers']}", "publisher": pub,
                           "accessed": "2026-12-12", "tier": "secondary"}
                          for u, pub in (CFG.get("producer_evidence", {}).get(iso, {}).get("src") or [])],
        }
        if note:
            rec["status_note"] = note
        if iso in CFG["political_notes"]:
            rec["political_note"] = CFG["political_notes"][iso]
        if iso in CFG["overseas"]:
            rec["overseas_of"] = CFG["overseas"][iso]["parent"]
        countries.append(rec)

    DATA.mkdir(exist_ok=True)
    (DATA / "countries.json").write_text(json.dumps(countries, ensure_ascii=False, indent=1))

    # ---- coverage check ----
    have = {c["iso2"] for c in countries}
    missing = sorted(target - have)
    forbidden = sorted(have & excluded)
    write_report(countries, oiv, oiv_positive, brief, excluded, aggregates, oiv_empty, missing, forbidden)
    print(f"countries: {len(countries)}  missing: {missing}  forbidden: {forbidden}")
    if missing or forbidden:
        sys.exit(1)


def fmt(m, unit=""):
    return "—" if m.get("value") is None else f"{m['value']:,.0f}{unit} ({m['year']})"


def write_report(countries, oiv, oiv_positive, brief, excluded, aggregates, oiv_empty, missing, forbidden):
    L = ["# Coverage report", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())} by `pipeline/src/build_countries.py`.", "",
         "## Method", "",
         f"- **OIV basis:** OIV Statistical Database, *Wine — Production* and *Vineyard — Surface Area*, all countries, 1995–2025, "
         f"exported {OIV_META['accessed']} from {OIV_META['source']} (Power BI *Export data*). A country is in scope if OIV records a "
         "positive value for either variable in any year.",
         "- **Brief minimum list** (section 3) is added on top. **Only the USA, Spain, Australia and Israel (and their territories) may be excluded.** "
         "The build fails if any other in-scope country is missing, or if a US/ES/AU record exists.",
         "- OIV *vineyard surface area* includes table-grape and drying-grape vineyards. Countries with vineyard area but no wine "
         "production are kept as `viticulture_only`: listed and shown, without wine regions.",
         "- **Status values:** `wine` (OIV wine production recorded) · `wine_unverified` (named in the brief, OIV shows no wine "
         "production; national source to attach) · `viticulture_only` · `historical_wine` (Iran).", "",
         "## Result", "",
         f"- In-scope countries: **{len(countries)}** · missing: **{len(missing)}** {missing or ''} · US/ES/AU records present: **{len(forbidden)}** {forbidden or ''}",
         f"- OIV countries with positive values: {len(oiv_positive)} (incl. excluded: {sorted(oiv_positive & excluded)})",
         f"- **Check: {'PASS' if not missing and not forbidden else 'FAIL'}**", ""]
    by = {}
    for c in countries:
        by.setdefault(c["status"], []).append(c)
    L += ["| Status | Count |", "|---|---|"] + [f"| `{k}` | {len(v)} |" for k, v in sorted(by.items())] + [""]
    L += ["## Countries", "",
          "| ISO | Country | Local name | Status | OIV wine prod. (1000 hl) | OIV vineyard (ha) | In brief | Region register | Notes |",
          "|---|---|---|---|---|---|---|---|---|"]
    for c in sorted(countries, key=lambda c: c["name"]["en"]):
        o = c["oiv"]
        national = c["region_register"].get("note") if c["iso2"] in ("AR", "CL", "GE", "CH", "KR", "ZA", "MD", "BR") else None  # national registers loaded, or a register note worth showing
        notes = "; ".join(x for x in [c.get("status_note"), national, ("overseas, shown with " + c["overseas_of"]) if c.get("overseas_of") else None,
                                      "political note" if c.get("political_note") else None] if x)
        L.append(f"| {c['iso2']} | {c['name']['en']} | {c['name']['local']} | `{c['status']}` | {fmt(o['wine_production_khl'])} | "
                 f"{fmt(o['vineyard_area_ha'])} | {'yes' if c['iso2'] in brief else 'no (added from OIV)'} | "
                 f"`{c['region_register']['status']}` | {notes} |")
    L += ["", "## Excluded (project rule)", "", "| ISO | Reason | OIV wine prod. (1000 hl) | OIV vineyard (ha) |", "|---|---|---|---|"]
    for iso in CFG["excluded"]:
        o = oiv.get(iso, {"wine": {}, "vine": {}})
        L.append(f"| {iso} | {CFG['excluded'][iso]} | {fmt(latest(o['wine'], ''))} | {fmt(latest(o['vine'], ''))} |")
    L += ["", "## OIV names not treated as countries", ""] + [f"- **{a}**: {CFG['oiv_aggregates'][a]}" for a in sorted(aggregates)]
    L += ["", "## OIV names with no positive wine or vineyard value (out of scope)", "",
          ", ".join(oiv_empty) + ".", ""]
    (PIPE / "coverage_report.md").write_text("\n".join(L))


if __name__ == "__main__":
    main()
