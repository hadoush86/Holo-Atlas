"""Switzerland: the federal directory of wine AOCs, "Répertoire suisse des appellations d'origine contrôlée (AOC) /
Schweizerisches Verzeichnis der kontrollierten Ursprungsbezeichnungen (KUB/AOC)", situation au 1er janvier 2026, Office
fédéral de l'agriculture (OFAG/BLW), kept under Art. 25 of the Ordonnance sur le vin (RS 916.140).
PDF saved in pipeline/raw/ch_blw/aoc_2026-01-01.pdf. The table has one column per level (cantonal, regional, local AOC);
the level of each name is read from its column position.

Hierarchy: a regional or local AOC is given its canton's cantonal AOC as parent (geographic containment; the register
groups them by canton). Vully (VD + FR) and Zürichsee (ZH + SZ) are intercantonal: one record each, no parent.

The UK register protects 85 Swiss wine names. Those that match a federal AOC are attached to it as a second source. The
others are not separate AOCs in the federal directory: they are Neuchâtel commune/locality designations used with AOC
Neuchâtel, and traditional wine names (Fendant, Dôle, Dorin, Salvagnin, Nostrano, ...). They are kept as records labelled
"Name protected in the UK (not a separate AOC in the federal directory)", under the cantonal AOC of their canton.
"""
import json, pathlib, re

import pdfplumber
from unidecode import unidecode

ROOT = pathlib.Path(__file__).resolve().parents[2]
PDF = ROOT / "pipeline" / "raw" / "ch_blw" / "aoc_2026-01-01.pdf"
URL = "https://www.blw.admin.ch/dam/it/sd-web/bQQd5jj01Ivw/AOC_KUB-AOC_DOC_1er%20janvier%202026.pdf"
ACCESSED = "2026-12-11"
SRC = {"url": URL, "title": "Répertoire suisse des appellations d'origine contrôlée (AOC) / Schweizerisches Verzeichnis der "
                            "KUB/AOC, situation au 1er janvier 2026",
       "publisher": "Office fédéral de l'agriculture OFAG / Bundesamt für Landwirtschaft BLW", "accessed": ACCESSED,
       "tier": "official", "note": "Art. 25 Ordonnance sur le vin (RS 916.140); cantonal, regional and local AOCs by canton."}
LEVELS = ("AOC cantonale", "AOC régionale", "AOC locale")
CANTON = {"AG": "Aargau", "AI": "Appenzell Innerrhoden", "AR": "Appenzell Ausserrhoden", "BE": "Bern / Berne",
          "BL": "Basel-Landschaft", "BS": "Basel-Stadt", "FR": "Fribourg / Freiburg", "GE": "Genève", "GL": "Glarus",
          "GR": "Graubünden / Grigioni", "JU": "Jura", "LU": "Luzern", "NE": "Neuchâtel", "NW": "Nidwalden", "OW": "Obwalden",
          "SG": "St. Gallen", "SH": "Schaffhausen", "SO": "Solothurn", "SZ": "Schwyz", "TG": "Thurgau", "TI": "Ticino", "UR": "Uri",
          "VD": "Vaud", "VS": "Valais / Wallis", "ZG": "Zug", "ZH": "Zürich"}
INTERCANTONAL = {"Vully": ["VD", "FR"], "Zürichsee": ["ZH", "SZ"]}
# UK names that are not federal AOCs: canton, and what they are
UK_EXTRA = {
    **{n: ("NE", "Neuchâtel commune or locality designation") for n in [
        "Auvernier", "Bevaix", "Boudry", "Bôle", "Champréveyres", "Chez-le-Bart", "Colombier", "Corcelles-Cormondrèche", "Cornaux",
        "Cortaillod", "Cressier", "Entre-deux-Lacs", "Fresens", "Hauterive", "La Béroche", "La Coudre", "Le Landeron", "Peseux",
        "Saint-Aubin-Sauges", "Saint-Blaise", "Vaumarcus", "Ville de Neuchâtel"]},
    **{n: ("VS", "Valais traditional wine name") for n in [
        "Dôle", "Fendant", "Johannisberg du Valais", "Malvoisie du Valais", "Ermitage du Valais / Hermitage du Valais",
        "Païen / Heida", "Goron"]},
    "Dorin": ("VD", "Vaud traditional wine name"), "Salvagnin": ("VD", "Vaud traditional wine name"),
    "Nostrano": ("TI", "Ticino traditional wine name"),
}


def k(s):
    return re.sub(r"[^a-z0-9]+", " ", unidecode(s).lower().replace("/", " ")).strip()


def parse():
    rows, canton = [], None
    with pdfplumber.open(PDF) as pdf:
        for pg in pdf.pages[2:]:
            words = [w for w in pg.extract_words() if 100 < w["top"] < 140]
            cols = sorted({round(w["x0"]) for w in words if w["text"] in ("cantonale", "regionale", "locale")})
            assert len(cols) == 3, cols
            for line in pg.extract_text_lines():
                if line["top"] < 140:
                    continue
                t, x = line["text"].strip(), line["x0"]
                m = re.match(r"^([A-Z]{2}) (.+?) (\d+)(.*)$", t)
                if m and x < cols[0] - 50:
                    canton = m.group(1) if m.group(1) != "BL" or "Stadt" not in t else "BS"  # the PDF prints BL for Basel-Stadt too
                    rest = m.group(4).strip()
                    if rest:  # "AI Appenzell Innerrhoden 1Appenzell Innerrhoden": entry on the same line
                        rows.append((rest, 0, canton))
                    continue
                lvl = min(range(3), key=lambda i: abs(cols[i] - x))
                rows.append((t, lvl, canton))
    return rows


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unidecode(s).lower()).strip("-")


def ch_records(uk_rows=(), uk_meta=None):
    rows = parse()
    assert len(rows) == 65, len(rows)  # 63 AOCs + Vully and Zürichsee listed in two cantons
    # existing ids (kept so links and tiles stay valid)
    old = {}
    for f in (ROOT / "data" / "regions").glob("ch-*.json"):
        r = json.loads(f.read_text())
        old[k(r["name"]["local"].split(" whether")[0])] = r["id"]
        old[k(" ".join([r["name"]["local"], *r["name"].get("alt", [])]))] = r["id"]
    uk = {}
    for row in uk_rows:
        title = re.sub(r"\s+", " ", row["title"]).strip()
        uk[k(title.split(" whether or not")[0])] = (title, row)
    recs, by_name, cantonal = [], {}, {}
    for name, lvl, ct in rows:
        if name in by_name:  # intercantonal second listing
            continue
        rid = old.get(k(name), f"ch-{slug(name)}")
        if lvl == 0:
            cantonal.setdefault(ct, rid)  # Ticino lists Rosso/Bianco/Rosato del Ticino as cantonal too
        rec = {"id": rid, "name": {"local": name}, "country": "CH", "parent": None, "children": [],
               "classification": {"scheme": "Switzerland: AOC (Ordonnance sur le vin, RS 916.140; cantonal registers, federal directory)",
                                  "level": LEVELS[lvl], "eu_type": None, "register_id": f"OFAG/BLW AOC {ct}" if name not in INTERCANTONAL
                                  else "OFAG/BLW AOC " + "+".join(INTERCANTONAL[name]),
                                  "status": "registered",
                                  "year_created": {"value": None, "note": "Creation date is in the cantonal register; not in the federal directory."},
                                  "governing_body": f"Canton {'/'.join(CANTON[c] for c in INTERCANTONAL.get(name, [ct]))} (cantonal AOC register); OFAG/BLW keeps the federal directory",
                                  "status_note": (f"Intercantonal AOC, registered in {' and '.join(CANTON[c] for c in INTERCANTONAL[name])}."
                                                  if name in INTERCANTONAL else f"Canton: {CANTON[ct]}.")},
               "identity_sources": [SRC],
               "completeness": {"phase": "index", "expert_reviewed": False, "missing": ["boundary", "all content groups"]}}
        rec["_canton"] = ct
        by_name[name] = rec
        recs.append(rec)
    for r in recs:
        if r["classification"]["level"] != LEVELS[0] and r["name"]["local"] not in INTERCANTONAL:
            r["parent"] = cantonal.get(r["_canton"])
    # UK rows: attach or keep as labelled extra records
    used = set()
    keyed = {k(r["name"]["local"]): r for r in recs}
    for key, (title, row) in uk.items():
        src = {"url": "https://www.gov.uk" + row["link"], "title": f"UK GI register: {title}",
               "publisher": "DEFRA, UK geographical indications register (GOV.UK)", "accessed": (uk_meta or {}).get("accessed", ACCESSED),
               "tier": "official", "note": "Protected in the UK under the UK-Switzerland agreement."}
        tgt = keyed.get(key) or (keyed.get("graubunden grigioni") if key == "graubunden grigioni" else None)
        if tgt:
            tgt["identity_sources"].append(src)
            tgt["classification"]["status_note"] += f" Also protected in the UK as \"{title}\"."
            if title.startswith("Ticino whether"):
                for n in ("Rosso del Ticino", "Bianco del Ticino", "Rosato del Ticino"):
                    by_name[n]["identity_sources"].append(src)
                    by_name[n]["classification"]["status_note"] += f" Covered in the UK by \"{title}\"."
            used.add(key)
            continue
        extra = next(((n, v) for n, v in UK_EXTRA.items() if k(n) == key), None)
        if not extra:
            continue
        n, (ct, what) = extra
        rid = old.get(key, f"ch-{slug(n)}")
        parts = [x.strip() for x in n.split(" / ")]
        recs.append({"id": rid, "name": {"local": parts[0], **({"alt": parts[1:]} if parts[1:] else {})}, "country": "CH",
                     "parent": cantonal.get(ct), "children": [],
                     "classification": {"scheme": "As protected in the UK GI register", "level": "Name protected in the UK (not a separate AOC in the federal directory)",
                                        "eu_type": None, "register_id": "UK " + row["link"].rsplit("/", 1)[-1], "status": "registered",
                                        "year_created": {"value": None, "note": "Not in the federal AOC directory."},
                                        "governing_body": None,
                                        "status_note": f"{what}, canton {CANTON[ct]}; used together with the canton's AOC. "
                                                       f"The OFAG/BLW directory of 1 January 2026 does not list it as an AOC of its own."},
                     "identity_sources": [src, SRC],
                     "completeness": {"phase": "index", "expert_reviewed": False, "missing": ["boundary", "all content groups"]},
                     "_canton": ct})
        used.add(key)
    for r in recs:
        r.pop("_canton", None)
    for r in recs:
        r["children"] = [x["id"] for x in recs if x["parent"] == r["id"]]
    return recs, sorted(set(uk) - used)


def write():
    uk = json.loads((ROOT / "pipeline" / "raw" / "uk_gi_wines.json").read_text())
    rows = [r for r in uk["rows"] if (r.get("country_of_origin") or [None])[0] == "switzerland"]
    recs, unmatched = ch_records(rows, uk)
    out = ROOT / "data" / "regions"
    for f in out.glob("ch-*.json"):
        f.unlink()
    for r in recs:
        (out / f"{r['id']}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    idx = [i for i in json.loads((out / "index.json").read_text()) if i["country"] != "CH"]
    idx += [{"id": r["id"], "name": r["name"]["local"], "alt": r["name"].get("alt"), "translit": None, "country": "CH",
             "type": r["classification"]["level"], "status": "registered", "register_id": r["classification"]["register_id"]}
            for r in recs]
    (out / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=0))
    print("CH records:", len(recs), "| federal AOCs:", sum(1 for r in recs if r["classification"]["level"].startswith("AOC")),
          "| UK rows:", len(rows), "| UK rows not placed:", unmatched)


if __name__ == "__main__":
    for r in parse():
        print(r)
