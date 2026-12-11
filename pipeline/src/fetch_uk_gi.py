"""UK geographical indications register (wines), via the GOV.UK search API (DEFRA protected food and drink names).

Includes UK wine GIs and third-country wine GIs protected in the UK under trade agreements (e.g. Switzerland, Georgia,
South Africa, Moldova). Used as an official register for countries whose own register is not reachable from here.
"""
import json, pathlib, time, requests
RAW = pathlib.Path(__file__).resolve().parents[1] / "raw"
API = "https://www.gov.uk/api/search.json"
FIELDS = "title,link,register,status,class_category,country_of_origin,protection_type,date_registration,date_application,traditional_term_grapevine_product_category"
UA = {"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)"}
rows, start = [], 0
while True:
    r = requests.get(API, headers=UA, timeout=60, params={"filter_format": "protected_food_drink_name", "filter_register": "wines",
                     "count": 500, "start": start, "fields": FIELDS})
    r.raise_for_status()
    d = r.json()
    rows += d["results"]
    start += 500
    if start >= d["total"]:
        break
    time.sleep(1)
(RAW / "uk_gi_wines.json").write_text(json.dumps({"source": "https://www.gov.uk/protected-food-drink-names", "api": API,
    "publisher": "Department for Environment, Food & Rural Affairs (DEFRA), UK GI register", "accessed": time.strftime("%Y-%m-%d"),
    "total": d["total"], "rows": rows}, ensure_ascii=False, indent=0))
print(d["total"], len(rows))
