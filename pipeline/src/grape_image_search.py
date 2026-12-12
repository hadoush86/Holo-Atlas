"""Find Commons photos for grapes that still have no picture, or only a drawing (12 Dec 2026 request: real photos).

Two searches, both on Wikimedia Commons only (no other image source; licences are checked later by grape_images.py):
  1. The variety's own Commons category (Wikidata P373 of the grape's Wikidata item): the file titles in it.
     -> pipeline/raw/commons/category_files.json  {grape id: [file titles]}
  2. Commons file search on the variety's name (display name and VIVC prime name), titles only.
     -> pipeline/raw/commons/name_search.json  {grape id: [file titles]}
grape_images.py then keeps a file only when its title says it shows grapes (not a bottle, leaf, vineyard, map ...),
names no other variety, and (for the name search) names this variety; and only under a free licence.

Usage: .venv/bin/python pipeline/src/grape_image_search.py [--limit N]
Cached: grapes already searched are skipped; delete the JSON files to search again.
"""
import json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import commons_api as C  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline/raw/commons"
MANIFEST = ROOT / "data/web/grape_images.json"
CAT, NAME, QCAT = RAW / "category_files.json", RAW / "name_search.json", RAW / "wikidata_p373_targets.json"


def load(p):
    return json.loads(p.read_text()) if p.exists() else {}


def targets():
    man = load(MANIFEST)
    out = []
    for f in (ROOT / "data/grapes").glob("*.json"):
        g = json.loads(f.read_text())
        if not isinstance(g, dict):
            continue
        if g["id"] in man and man[g["id"]].get("kind") == "photo":
            continue
        out.append(g)
    # most-used grapes first (named in more regions)
    out.sort(key=lambda g: (-len(g.get("regions") or []), g["id"]))
    return out


def p373(gs):
    """Commons category of each grape's Wikidata item (P373), via the Wikidata query service."""
    have = load(QCAT)
    todo = [g for g in gs if g.get("wikidata") and g["id"] not in have]
    for i in range(0, len(todo), 150):
        chunk = todo[i:i + 150]
        q = "SELECT ?item ?cat WHERE { VALUES ?item { %s } ?item wdt:P373 ?cat }" % " ".join("wd:" + g["wikidata"] for g in chunk)
        d = C.get("https://query.wikidata.org/sparql", {"query": q}, pause=2.0)
        by = {}
        for b in d["results"]["bindings"]:
            by[b["item"]["value"].rsplit("/", 1)[1]] = b["cat"]["value"]
        for g in chunk:
            have[g["id"]] = by.get(g["wikidata"])
        QCAT.write_text(json.dumps(have, ensure_ascii=False, indent=0, sort_keys=True))
        print("P373", i + len(chunk), "/", len(todo), flush=True)
    return have


def category_files(gs, cats):
    out = load(CAT)
    for n, g in enumerate(gs, 1):
        c = cats.get(g["id"])
        if not c or g["id"] in out:
            continue
        d = C.commons({"list": "categorymembers", "cmtitle": "Category:" + c, "cmtype": "file", "cmlimit": 200}, pause=6.0)
        out[g["id"]] = [m["title"][5:] for m in d["query"]["categorymembers"]]
        if n % 20 == 0:
            CAT.write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True))
            print("categories", n, "/", len(gs), flush=True)
    CAT.write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True))
    return out


def names_of(g):
    out = []
    for x in (g["display_name"], g["prime_name"].title()):
        x = x.replace('"', "").strip()
        if len(x) > 3 and x.lower() not in [y.lower() for y in out]:
            out.append(x)
    return out


def name_search(gs):
    """Commons file search on titles, one request per variety name (CirrusSearch ignores intitle: inside OR
    groups, so names can't be batched). grape_images.py decides which title, if any, is used."""
    out = load(NAME)
    todo = [g for g in gs if g["id"] not in out]
    for i, g in enumerate(todo):
        titles = []
        for x in names_of(g):
            d = C.commons({"list": "search", "srsearch": 'filetype:bitmap intitle:"%s"' % x, "srnamespace": 6,
                           "srlimit": 50, "srprop": ""}, pause=4.0)
            titles += [s["title"][5:] for s in d["query"]["search"] if s["title"][5:] not in titles]
        out[g["id"]] = titles
        NAME.write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True))
        if i % 20 == 0:
            print("name search", i + 1, "/", len(todo), flush=True)
    return out


if __name__ == "__main__":
    gs = targets()
    if "--limit" in sys.argv:
        gs = gs[:int(sys.argv[sys.argv.index("--limit") + 1])]
    print("grapes without a photo:", len(gs), flush=True)
    t = time.time()
    cats = p373(gs)
    name_search(gs)
    category_files(gs, cats)
    print("done in", round(time.time() - t), "s", flush=True)
