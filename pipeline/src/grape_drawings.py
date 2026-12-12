"""Hand drawings of named grape varieties on Wikimedia Commons, for grapes that have no photo.

The owner allowed hand illustrations that are close to the real variety's colour and shape where no real photo
exists (12 Dec 2026). Ampelographic drawings are made from the named variety itself, so they qualify. This lists the
files of the ampelography collections on Commons and keeps a file only when its title names exactly one grape of the
catalogue (display name, VIVC prime name, or a VIVC synonym that no other grape carries). Matches are written to
pipeline/raw/commons/drawings.json; grape_images.py uses them after photos, and every pick is checked by eye before it
ships (pipeline/raw/commons/grape_images_rejected.json).
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

import commons_api as C

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline/raw/commons"
OUT = RAW / "drawings.json"
LISTING = RAW / "drawing_categories.json"

CATEGORIES = [
    "Ampelographic drawings by Vinzenz and Conrad Kreuzer",
    "Ampelographic drawings by Claire Felloni",
    "Ampélographie: Traité général de viticulture",
    "Grapes - botanical illustrations",
]
MAX_DEPTH = 2
IMG = re.compile(r"\.(jpe?g|png|tiff?|webp)$", re.I)
# Words in a title that are not part of the variety's name.
NOISE = re.compile(r"\b(viala|vermorel|ampelographie|ampélographie|ampelography|kreuzer|felloni|planche|pl|tafel|plate|"
                   r"cepage|cépage|vitis|vinifera|grape|grapes|traube|trauben|weintraube|raisin|uva|drawing|illustration|"
                   r"botanical|lithographie|amplelographie|goethe|cepage de france|cepage|c|v|k|cc|jpg|jpeg|png|tif|tiff|\d+)\b", re.I)
ARTICLES = re.compile(r"^(de|du|des|la|le|les|l|d)\s+")


def nm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def list_category(cat, depth, seen, files):
    if cat in seen or depth > MAX_DEPTH:
        return
    seen.add(cat)
    cont = {}
    while True:
        d = C.commons({"list": "categorymembers", "cmtitle": "Category:" + cat, "cmtype": "file|subcat", "cmlimit": 500, **cont})
        for m in d["query"]["categorymembers"]:
            t = m["title"]
            if t.startswith("File:") and IMG.search(t):
                files.setdefault(t[5:], cat)
            elif t.startswith("Category:"):
                list_category(t[9:], depth + 1, seen, files)
        if "continue" not in d:
            break
        cont = d["continue"]
    print("listed", cat, len(files), flush=True)


def grapes():
    G = {}
    for p in (ROOT / "data/grapes").glob("*.json"):
        d = json.loads(p.read_text())
        if isinstance(d, dict) and "prime_name" in d:
            G[p.stem] = d
    return G


def matcher(G):
    names, syn = {}, {}
    for k, g in G.items():
        for x in (g.get("display_name") or "", g.get("prime_name") or ""):
            if x:
                names.setdefault(nm(x), set()).add(k)
        for s_ in g.get("synonyms", []):
            if s_.get("search") is not False:
                syn.setdefault(nm(s_["name"]), set()).add(k)
    return names, syn


def variants(title):
    t = IMG.sub("", title)
    t = re.sub(r"[_()\[\],.;:–-]+", " ", t)
    t = re.sub(r"\s+", " ", NOISE.sub(" ", nm(t))).strip()
    yield t
    a = ARTICLES.sub("", t)
    if a != t:
        yield a


def match(title, names, syn):
    for t in variants(title):
        if len(t) < 4:
            continue
        c = names.get(t)
        if c and len(c) == 1:
            return next(iter(c)), "name"
        c = syn.get(t)
        if c and len(c) == 1:
            return next(iter(c)), "VIVC synonym"
    return None


def usda_names(files):
    """The USDA Pomological Watercolor files are titled by number; the variety is named in the file's description
    (for example "Image of the Concord variety of grapes"). Read it from Commons' own metadata."""
    from grape_images import imageinfo, plain
    usda = [f for f, c in files.items() if c == "USDA Pomological watercolors of grapes"]
    info = imageinfo(set(usda))
    out = {}
    for f in usda:
        em = (info.get(f) or {}).get("extmetadata", {})
        desc = plain((em.get("ImageDescription") or {}).get("value")) + " " + plain((em.get("ObjectName") or {}).get("value"))
        m = re.search(r"Image of the (.+?) variety of grapes", desc)
        if m:
            out[f] = m.group(1).strip()
    return out


def main():
    if "--match-only" not in sys.argv or not LISTING.exists():
        files, seen = {}, set()
        for cat in CATEGORIES:
            list_category(cat, 0, seen, files)
        LISTING.write_text(json.dumps(files, ensure_ascii=False, indent=0, sort_keys=True))
    files = json.loads(LISTING.read_text())
    G = grapes()
    names, syn = matcher(G)
    named = usda_names(files)
    out = {}
    for f, cat in sorted(files.items()):
        m = match(named.get(f, f), names, syn)
        if m:
            k, how = m
            out.setdefault(k, {"file": f, "category": cat, "matched_by": how})
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True))
    print("files", len(files), "matched grapes", len(out))


if __name__ == "__main__":
    main()
