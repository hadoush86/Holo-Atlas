"""Chile: the label terms "Andes", "Entre Cordilleras" and "Costa" of Decreto 464, art. 5 bis (LeyChile consolidated
text in pipeline/raw/cl_sag/). Sets classification.label_term on each area the article lists, and on the Valle de
Casablanca subregion (Costa). Keeps each file's trailing newline."""
import json
import pathlib
import re

from unidecode import unidecode

from cl_decreto464 import SRC, TXT

ROOT = pathlib.Path(__file__).resolve().parents[2]
MEANING = {"Andes": "influence of the Andes", "Entre Cordilleras": "influence of the Central Valley between the two mountain ranges",
           "Costa": "influence of the Pacific Ocean"}
key = lambda s: re.sub(r"[\s-]+", " ", unidecode(s).lower()).strip()

text = TXT.read_text()
areas = {}
for term in MEANING:
    m = re.search(r'Podrán señalar el término "' + term + r'", los vinos provenientes de las siguientes áreas: (.*?)\.\n', text)
    for a in re.split(r", | y ", m.group(1)):
        areas[key(a)] = term
areas[key("Valle de Casablanca")] = "Costa"  # same article, second paragraph: the Casablanca subregion
src = {**SRC, "note": "Article 5 bis: label terms Andes, Entre Cordilleras and Costa."}
n = 0
for f in sorted((ROOT / "data/regions").glob("cl-*.json")):
    raw = f.read_text()
    r = json.loads(raw)
    term = areas.pop(key(r["name"]["local"]), None)
    if not term:
        continue
    r["classification"]["label_term"] = {
        "term": term,
        "note": f'Labels may add "{term}" ({MEANING[term]}) when at least 85% of the wine comes from areas the decree lists '
                f"for that term and is declared to the SAG.",
        "sources": [src]}
    f.write_text(json.dumps(r, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else ""))
    n += 1
print("Chile label terms:", n, "records; not matched:", sorted(areas))
