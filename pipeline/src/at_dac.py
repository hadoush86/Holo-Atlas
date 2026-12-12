"""Austria: mark the 18 DAC areas (Districtus Austriae Controllatus) from the DAC regulations in force on the
federal legal information system (RIS), list in pipeline/raw/ris/dac_in_force_2026-12-12.json.
Sets classification.national_tier = "DAC", tier_note and national_tier_source. Keeps each file's trailing newline."""
import json
import pathlib
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIST = json.loads((ROOT / "pipeline/raw/ris/dac_in_force_2026-12-12.json").read_text())


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return "at-" + "-".join("".join(c if c.isalnum() else " " for c in s).split())


n = 0
for gnr, e in LIST.items():
    f = ROOT / "data/regions" / f"{slug(e['name'])}.json"
    if not f.exists():
        print("no record for", e["name"])
        continue
    raw = f.read_text()
    r = json.loads(raw)
    cl = r["classification"]
    cl["national_tier"] = "DAC"
    cl["tier_note"] = (f"Districtus Austriae Controllatus: the area's regionally typical quality wine, with its own grapes and rules set by "
                       f"the {e['short_title']} (in force on 12 Dec 2026). Wines that do not meet it are sold under the wider region's name.")
    cl["national_tier_source"] = {
        "url": f"https://www.ris.bka.gv.at/GeltendeFassung.wxe?Abfrage=Bundesnormen&Gesetzesnummer={gnr}",
        "title": f"{e['short_title']}, consolidated text (Gesetzesnummer {gnr})",
        "publisher": "Rechtsinformationssystem des Bundes (RIS), Bundeskanzleramt; official legal text, free of copyright under § 7 UrhG",
        "accessed": "2026-12-12", "tier": "official"}
    f.write_text(json.dumps(r, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else ""))
    n += 1
print("Austrian DAC areas:", n, "of", len(LIST))
