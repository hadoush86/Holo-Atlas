"""Grape candidate list: every Wikidata item carrying a VIVC ID (P3904), enriched from the VIVC passport page.

VIVC (Vitis International Variety Catalogue, JKI Geilweilerhof) is the identity reference. Wikidata is used only
to enumerate candidate VIVC numbers; every grape fact we keep comes from the VIVC passport page itself.
Polite: 1 request/second, resumable cache in pipeline/raw/vivc/ (one JSON per VIVC number).
"""
import html
import json
import pathlib
import re
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
CACHE = RAW / "vivc"
CACHE.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)"}
WD = "https://query.wikidata.org/sparql"
Q = """SELECT ?item ?vivc ?itemLabel WHERE { ?item wdt:P3904 ?vivc .
 SERVICE wikibase:label { bd:serviceParam wikibase:language "en,fr,de,it,pt". } }"""
PASSPORT = "https://www.vivc.de/index.php?r=passport%2Fview&id={}"


def _clean(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip() or None


def parse(page):
    """Parse the VIVC passport detail table (<th>label</th><td><div class="kv-attribute">value</div>)."""
    rows = re.findall(r'(?s)<th[^>]*>(.*?)</th>\s*<td[^>]*>\s*<div class="kv-attribute">(.*?)</div>', page)
    if not rows:
        return None
    out = {}
    for k, v in rows:
        k = _clean(k)
        if k:
            out[k] = _clean(v)
    flat = re.sub(r"(?s)<(script|style).*?</\1>", "", page)
    flat = re.sub(r"(\s*\|\s*)+", " | ", html.unescape(re.sub(r"<[^>]+>", " | ", flat)))
    m = re.search(r"\| Synonyms: (\d+) \|(.*?)\| (?:©|Links to|Table)", flat)
    out["synonyms"] = [s.strip() for s in m.group(2).split("|") if s.strip()] if m else []
    out["synonym_count"] = int(m.group(1)) if m else 0
    return out


def candidate_ids():
    lst = RAW / "wikidata_vivc.json"
    if not lst.exists():
        r = requests.get(WD, params={"query": Q, "format": "json"}, headers=UA, timeout=120)
        r.raise_for_status()
        rows = [{"wikidata": b["item"]["value"].rsplit("/", 1)[1], "vivc": b["vivc"]["value"],
                 "label": b["itemLabel"]["value"]} for b in r.json()["results"]["bindings"]]
        lst.write_text(json.dumps({"source": WD, "query": Q, "accessed": time.strftime("%Y-%m-%d"),
                                   "rows": rows}, ensure_ascii=False, indent=1))
    rows = json.loads(lst.read_text())["rows"]
    return sorted({r["vivc"] for r in rows if r["vivc"].isdigit()}, key=int)


def fetch(vid):
    f = CACHE / f"{vid}.json"
    if f.exists():
        return json.loads(f.read_text())
    url = PASSPORT.format(vid)
    for attempt in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            r.raise_for_status()
            break
        except requests.RequestException:
            time.sleep(5 * (attempt + 1))
    else:
        return None
    rec = {"vivc": vid, "url": url, "accessed": time.strftime("%Y-%m-%d"), "passport": parse(r.text)}
    f.write_text(json.dumps(rec, ensure_ascii=False))
    time.sleep(1.0)
    return rec


def main():
    ids = candidate_ids()
    print("vivc ids", len(ids), flush=True)
    fails = []
    for n, vid in enumerate(ids):
        rec = fetch(vid)
        if rec is None:
            fails.append(vid)
        if n % 100 == 0:
            print(n, vid, rec and rec["passport"] and rec["passport"].get("Prime name"), flush=True)
    print("done; failures:", fails, flush=True)


if __name__ == "__main__":
    main()
