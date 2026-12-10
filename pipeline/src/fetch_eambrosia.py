"""Download every wine GI record from the EU eAmbrosia register (public API used by the official register web app)."""
import json, time, sys, pathlib, requests
API = "https://ec.europa.eu/geographical-indications-register/eambrosia-public-api/api/gi-applications/filter"
UA = {"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)", "Content-Type": "application/json"}
out = pathlib.Path(__file__).resolve().parents[1] / "raw" / "eambrosia_wine.json"

def page(first, rows=200):
    body = {"cnCode": [], "cnCodes": [], "filters": [{"fieldName": "qualityProductTypeId", "fieldValue": ["1"]}],
            "first": first, "lang": "en", "sortField": "", "sortOrder": 1, "rows": rows, "registerId": None}
    r = requests.post(API, json=body, headers=UA, timeout=120); r.raise_for_status(); return r.json()

def main():
    first, res = 0, []
    total = page(0, 1)["count"]
    while first < total:
        res += page(first)["results"]; first += 200; time.sleep(0.5)
    assert len(res) == total, (len(res), total)
    out.write_text(json.dumps({"source": API, "accessed": time.strftime("%Y-%m-%d"), "count": total, "results": res}, ensure_ascii=False, indent=1))
    print("saved", total)
if __name__ == "__main__": main()
