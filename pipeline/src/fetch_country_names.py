"""Country names from Wikidata: ISO 3166-1 alpha-2 (P297) -> item label in each official language (P37 -> P424).

Used only for the endonym display name (secondary source). Also keeps P1705 native labels as alternatives.
"""
import json, pathlib, time, requests
RAW = pathlib.Path(__file__).resolve().parents[1] / "raw"
Q = """SELECT ?iso ?en ?code ?label WHERE {
  ?c wdt:P297 ?iso . ?c rdfs:label ?en FILTER(lang(?en)="en")
  OPTIONAL { ?c wdt:P37 ?lang . ?lang wdt:P424 ?code . ?c rdfs:label ?label FILTER(lang(?label)=?code) } }"""
r = requests.get("https://query.wikidata.org/sparql", params={"query": Q, "format": "json"},
                 headers={"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)"}, timeout=180)
r.raise_for_status()
out = {}
for b in r.json()["results"]["bindings"]:
    e = out.setdefault(b["iso"]["value"], {"en": b["en"]["value"], "official_labels": []})
    if "label" in b:
        x = {"lang": b["code"]["value"], "name": b["label"]["value"]}
        if x not in e["official_labels"]: e["official_labels"].append(x)
(RAW / "wikidata_country_names.json").write_text(json.dumps({"source": "https://query.wikidata.org/sparql", "query": Q,
    "accessed": time.strftime("%Y-%m-%d"), "countries": out}, ensure_ascii=False, indent=1))
print(len(out))
