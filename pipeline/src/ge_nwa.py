"""Georgia: wine appellations of origin as listed by the National Wine Agency of Georgia (LEPL, Ministry of Environmental
Protection and Agriculture), "Protected Designations of Origin (PDO)" at https://wine.gov.ge/En/Wine (33 entries) with the
Georgian-language pages at https://wine.gov.ge/Ge/Wine/<n>. Each page gives the appellation name, the Sakpatenti
registration number and the registration date. Pages were read with a headless browser and saved verbatim in
pipeline/raw/ge_nwa/ge_pdo_pages.json (English) and ge_pdo_pages_ka.json (Georgian).

Where the English page omits the number or date, the Georgian page is used (Bolnisi, Obcha, Lechkhumi, Racha); where the
Georgian page omits it, the English page is used. Registration number 988 does not appear on either list; nothing is
invented for it.

The 18 appellations protected in the UK (UK-Georgia agreement) keep their existing ids, and their UK register rows are
attached as a second official source.

The agency's "Viticulture and Winemaking Regions" page (pipeline/raw/ge_nwa/regions_en.txt) names the region of some
appellations in its prose (19 for Kakheti, Atenuri for Kartli, Sviri for Imereti, Khvanchkara and Tvishi for Racha-Lechkhumi).
Those regions are descriptive, not legal units, so they are recorded as a note, not as parents.

`ge_records(uk_rows, uk_meta)` is used by build_regions.py. Run this file directly to replace only the Georgian records.
"""
import json, pathlib, re
from unidecode import unidecode

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline" / "raw" / "ge_nwa"
ACCESSED = "2026-12-11"
LIST = {"url": "https://wine.gov.ge/En/Wine", "title": "Protected Designations of Origin (PDO)",
        "publisher": "National Wine Agency of Georgia (LEPL, Ministry of Environmental Protection and Agriculture)",
        "accessed": ACCESSED, "tier": "official", "note": "List of Georgian wine appellations of origin with Sakpatenti registration numbers."}
REGION_PAGE = "https://wine.gov.ge/En/WineMakingRegions"
# id kept from the UK-register load (UK slug of the Latin name) where it differs from the agency's English name
KEEP_ID = {"Kakheti": "ge-kakheti-kakhuri"}
# English name on the agency list -> UK title (Latin part) where they differ
UK_NAME = {"Kakheti": "Kakheti (Kakhuri)"}
# regions named for an appellation in the agency's regions page prose
KAKHETI = ["Tsinandali", "Gurjaani", "Vazisubani", "Manavi", "Kardenakhi", "Tibaani", "Kakheti", "Kotekhi", "Napareuli", "Mukuzani",
           "Teliani", "Kindzmarauli", "Akhasheni", "Kvareli", "Kisi Magraani", "Akhoebi", "Tsarapi", "Akhmeta", "Saperavi Khashmi"]
NWA_REGION = {**{n: "Kakheti" for n in KAKHETI}, "Atenuri": "Kartli", "Sviri": "Imereti", "Khvanchkara": "Racha-Lechkhumi",
              "Tvishi": "Racha-Lechkhumi"}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unidecode(s).lower()).strip("-")


def _body(text, anchor, head):
    a = text.find(head + "\n", text.find(anchor))
    for end in ("DOWNLOAD FILE", "Qvevri Wine\nVarieties", "ქვევრის ღვინო\nჯიშები"):
        b = text.find(end, a)
        if b > 0:
            return text[a + len(head) + 1:b]
    return text[a + len(head) + 1:]


def _year(d):
    y = re.search(r"(20\d\d)", d or "")
    return int(y.group(1)) if y else None


def parse():
    en = json.loads((RAW / "ge_pdo_pages.json").read_text())
    ka = json.loads((RAW / "ge_pdo_pages_ka.json").read_text())
    out = []
    for e, k in zip(en, ka):
        assert e["url"].rsplit("/", 1)[1] == k["url"].rsplit("/", 1)[1]
        eb = _body(e["text"], "Contact\nGeorgian Wine", "Protected Designations of Origin (PDO)")
        kb = _body(k["text"], "კონტაქტი\nქართული ღვინო", "ადგილწარმოშობის დასახელების ღვინოები")
        el = [x.strip() for x in eb.split("\n") if x.strip()]
        kl = [x.strip() for x in kb.split("\n") if x.strip()]
        name_en = el[0].title() if el[0].isupper() else el[0]
        name_en = re.sub(r"\s*\(.*\)$", "", name_en).strip()  # "Akhmeta (Akhmetis Mtsvane)" -> "Akhmeta"; detail kept as alt
        alt_en = re.search(r"\((.*)\)", el[0])
        n_en = re.search(r"(?:NUMBER OF REGISTRATION:?|REGISTRATION\s*№)\s*(\d+)", eb)
        n_ka = re.search(r"რეგისტრაციის\s*№\s*(\d+)", kb)
        d_en = re.search(r"DATE OF REGISTRATION:?\s*([\d/. ]+\d)", eb)
        d_ka = re.search(r"რეგისტრაციის თარიღი:?\s*([\d/. ]+\d)", kb)
        num = (n_en or n_ka) and (n_en or n_ka).group(1)
        if n_ka and n_en:
            assert n_ka.group(1) == n_en.group(1), (name_en, n_ka.group(1), n_en.group(1))
        date = (d_en or d_ka) and (d_en or d_ka).group(1).strip()
        out.append({"page": e["url"], "page_ka": k["url"], "en": name_en, "en_alt": alt_en.group(1) if alt_en else None,
                    "ka": kl[0], "number": num, "date": date, "num_from": "en" if n_en else "ka" if n_ka else None,
                    "application": re.search(r"APPLICATION\s*№\s*([\d/]+)", eb) and re.search(r"APPLICATION\s*№\s*([\d/]+)", eb).group(1)})
    return out


def ge_records(uk_rows=(), uk_meta=None):
    P = parse()
    assert len(P) == len({p["en"] for p in P}), "duplicate names"
    uk_by = {}
    for row in uk_rows:
        title = re.sub(r"\s+", " ", row["title"]).strip()
        latin = re.match(r"^[^A-Za-z]+\s+([A-Za-z].*)$", title).group(1)
        uk_by[latin] = (title, row)
    recs, used = [], set()
    for p in P:
        en = p["en"]
        if en == "Ateni":
            en = "Atenuri"  # the agency's list heading is "Atenuri", page text "ATENI (ATENURI)"
        i = KEEP_ID.get(en, f"ge-{slug(en)}")
        alt = [a for a in [p["en_alt"]] if a and a.lower() != en.lower()]
        src = {"url": p["page"], "title": f"National Wine Agency of Georgia: {en}", "publisher": LIST["publisher"],
               "accessed": ACCESSED, "tier": "official",
               "note": f"Georgian page: {p['page_ka']}" + (" (registration number taken from the Georgian page)" if p["num_from"] == "ka" else "")}
        note = f"Registration date as shown by the agency: {p['date']}." if p["date"] else "Registration date not shown by the agency."
        if en in NWA_REGION:
            note += (f" The National Wine Agency's regions page ({REGION_PAGE}) names it under {NWA_REGION[en]}"
                     " (a descriptive viticulture region, not a legal unit).")
        rec = {"id": i, "name": {"local": p["ka"], "translit": en, **({"alt": alt} if alt else {})}, "country": "GE",
               "parent": None, "children": [],
               "classification": {"scheme": "Georgia: appellation of origin (Law of Georgia on Vine and Wine; registered by Sakpatenti)",
                                  "level": "Appellation of origin (ადგილწარმოშობის დასახელება)", "eu_type": None,
                                  "register_id": f"Sakpatenti AO No. {p['number']}" if p["number"] else "Sakpatenti AO (number not shown)",
                                  "status": "registered",
                                  "year_created": ({"value": _year(p["date"]), "unit": "year", "sources": [src],
                                                    "note": "Year of registration as an appellation of origin."}
                                                   if _year(p["date"]) else {"value": None, "note": "Registration date not shown by the agency."}),
                                  "governing_body": "National Wine Agency of Georgia; Sakpatenti (National Intellectual Property Center)",
                                  "status_note": note},
               "identity_sources": [LIST, src],
               "completeness": {"phase": "index", "expert_reviewed": False, "missing": ["boundary", "all content groups"]}}
        uk = uk_by.get(UK_NAME.get(en, en))
        if uk:
            title, row = uk
            used.add(UK_NAME.get(en, en))
            rec["identity_sources"].append({"url": "https://www.gov.uk" + row["link"], "title": f"UK GI register: {title}",
                                            "publisher": "DEFRA, UK geographical indications register (GOV.UK)",
                                            "accessed": (uk_meta or {}).get("accessed", ACCESSED), "tier": "official",
                                            "note": "Protected in the UK under the UK-Georgia agreement."})
            rec["classification"]["status_note"] += f" Also protected in the UK as \"{title}\" (registered {row.get('date_registration')})."
        recs.append(rec)
    unmatched = sorted(set(uk_by) - used)
    return recs, unmatched


def write():
    uk = json.loads((ROOT / "pipeline" / "raw" / "uk_gi_wines.json").read_text())
    rows = [r for r in uk["rows"] if (r.get("country_of_origin") or [None])[0] == "georgia"]
    recs, unmatched = ge_records(rows, uk)
    out = ROOT / "data" / "regions"
    for f in out.glob("ge-*.json"):
        f.unlink()
    for r in recs:
        (out / f"{r['id']}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    idx = [i for i in json.loads((out / "index.json").read_text()) if i["country"] != "GE"]
    idx += [{"id": r["id"], "name": r["name"]["local"], "alt": r["name"].get("alt"), "translit": r["name"]["translit"], "country": "GE",
             "type": r["classification"]["level"], "status": "registered", "register_id": r["classification"]["register_id"]}
            for r in recs]
    (out / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=0))
    print("GE records:", len(recs), "| UK rows:", len(rows), "| UK rows not matched:", unmatched)


if __name__ == "__main__":
    for p in parse():
        print(p["en"], "|", p["ka"], "|", p["number"], p["num_from"], "|", p["date"], "|", p["en_alt"], p["application"])
