"""Grape pictures from Wikimedia Commons (manifest only; images are served by Wikimedia).

Source chain (no invented data):
  1. Wikidata: grape varieties carrying a VIVC variety number (P3904) and an image (P18), saved in
     pipeline/raw/commons/wikidata_grape_images.json; matched to our grape ids by VIVC number
     -> pipeline/raw/commons/grape_files.json (grape id -> Commons file name).
  2. Commons API imageinfo + extmetadata (author, licence, credit, thumbnail URL)
     -> pipeline/raw/commons/commons_imageinfo.json.
  3. This script keeps only free licences (public domain, CC0, CC BY, CC BY-SA, Free Art License) and writes
     data/web/grape_images.json with Wikimedia thumbnail URLs at standard widths (500 and 960 px) and the attribution
     each licence requires. Images under any other licence are skipped and listed in grape_images_skipped.json.

Why not self-hosted: upload.wikimedia.org rate-limits this build environment (HTTP 429, Retry-After 600 s after three
files), so the browser loads the thumbnails from Wikimedia directly, which Commons permits with attribution.

Kind: "illustration" for Viala & Vermorel, Ampélographie (1901-1910) plates and other drawings; "photo" otherwise.
Usage: .venv/bin/python pipeline/src/grape_images.py
"""
import html, json, re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline/raw/commons"
MANIFEST = ROOT / "data/web/grape_images.json"

FREE = re.compile(r"^(public domain|pd\b|cc0|cc by(-sa)? [\d.]+( \w\w)?$|cc by(-sa)?$|fal$|no restrictions|copyrighted free use|attribution$)", re.I)
STD = (500, 960)

# Screened by hand: the Wikidata image is not a picture of this variety's grapes (reviewed titles and files).
EXCLUDE = {
    "alexandroouli": "winery photo, no grapes", "avarengo": "basket of Nebbiolo, a different variety",
    "ehrenfelser": "Burg Ehrenfels castle, not the grape", "geneva": "book page", "giro-nero": "glass of wine",
    "humagne-blanche": "vineyard at Sarragachies (Gers), not Humagne", "mollard": "estate photo", "mouraton": "vineyard landscape",
    "parkent": "postage stamps", "ribolla-gialla": "cellar event", "sagrantino": "town view", "sheridan": "nursery catalogue",
    "transparent": "fruit-growers' report page", "sibirkovyi": "bottle of wine", "tibouren": "bottles of rosé",
    "vinhao": "wine made from Espadeiro, a different variety", "concord-4n": "Eaton grape, a different variety",
    "stanusina-crna": "captioned Merlot", "koshu": "vineyard landscape", "zlahtina": "vineyard landscape",
    "trousseau-noir": "vineyard, variety not identifiable", "schuyler": "Boskoop Glory, a different variety",
    "parellada": "unnamed white grapes",
}  # Wikimedia's standard thumbnail steps (https://w.wiki/GHai)


# Screened by eye on 12 Dec 2026: every picked picture was looked at in a Commons gallery. These files are not a
# picture of this variety's grapes (bottles, leaves, signs, landscapes) or carry a name that VIVC also gives another
# variety. A rejected file is passed over and the next candidate, if any, is tried.
REJECTED = json.loads((Path(__file__).resolve().parents[1] / "raw/commons/grape_images_rejected.json").read_text())
# Screened by eye: the picked file is a painting or drawing, not a photograph.
KIND_FIX = {"agawam": "illustration", "aligote": "illustration", "roussanne": "illustration"}


def plain(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def kind(name, em):
    cats = (em.get("Categories", {}) or {}).get("value", "")
    blob = (name + " " + cats).lower()
    if any(w in blob for w in ("ampélographie", "ampelographie", "ampelography", "viala", "vermorel", "illustration", "drawing", "pomona")):
        return "illustration"
    return "photo"


def thumb(ii, w):
    """Commons thumbnail URL at width w, from the API's own thumbnail URL (same path scheme), or the original if smaller."""
    if ii["width"] <= w:
        return ii["url"]
    u = urlsplit(ii["thumburl"])
    path = re.sub(r"/\d+px-([^/]+)$", lambda m: "/%dpx-%s" % (w, m.group(1)), u.path)
    return "https://upload.wikimedia.org" + path


import sys
sys.path.insert(0, str(Path(__file__).parent))

# plate titles whose variety the title names by a synonym that is ambiguous; resolved by hand (ampelographic usage)
PLATE_FIX = {"Arintho - Ampélographie.png": "arinto", "Arvine Viala Vermorel.jpg": "arvine-petite",
             "Donzellinho branco.jpg": "donzelinho-branco", "Frankenthal - Ampélographie.jpg": "schiava-grossa",
             "Inzolia - Ampélographie.jpg": "ansonica", "Oriou.jpg": "petit-rouge", "Grenache N.jpg": "garnacha-tinta",
             "Grenache B.jpg": "garnacha-blanca", "Catarratto - Ampélographie.jpg": "catarratto-bianco-comune",
             "Merlot - Amplélographie.jpg": "merlot-noir", "Ugni blanc (Trebbiano) - Ampélographie.jpg": "trebbiano-toscano",
             "Palomino commun - Ampélographie.jpg": "palomino-fino", "Nieluccio - Ampélographie.png": "sangiovese",
             "Gewürztramine Viala et Vermorelr.jpg": "gewuerztraminer", "Tinto cão par Alexis Kreyder.jpg": "tinto-cao",
             "Mission aka Listan prieto Viala Vermorel.jpg": "listan-prieto", "Maccabeo blanc.jpg": "viura",
             "Altesse savoie.jpg": "altesse", "Persan Savoie.jpg": "persan", "Gamay blanc.jpg": "melon",
             "Verdat blanc Viala et Vermorel.jpg": None, "Braucol Fer servadou.jpg": "fer"}


def nm(s):
    import unicodedata
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip()


def grapes():
    out = {}
    for f in (ROOT / "data/grapes").glob("*.json"):
        g = json.loads(f.read_text())
        if isinstance(g, dict):
            out[g["id"]] = g
    return out


def plates(G):
    names, syn = {}, {}
    for k, g in G.items():
        for x in (g["display_name"], g["prime_name"]):
            names.setdefault(nm(x), set()).add(k)
        for s_ in g["synonyms"]:
            if s_.get("search") is not False:
                syn.setdefault(nm(s_["name"]), set()).add(k)
    hit = {}
    for f in json.load(open(RAW / "viala_vermorel_files.json")):
        if f in PLATE_FIX:
            if PLATE_FIX[f] in G:
                hit.setdefault(PLATE_FIX[f], f)
            continue
        t = re.sub(r"\.(jpe?g|png|tiff?)$", "", f, flags=re.I)
        t = re.split(r"\s*[-–(,]?\s*(viala|ampelographie|ampélographie|\bpl\.|planche)", t, flags=re.I)[0]
        c = names.get(nm(t)) or (syn.get(nm(t)) if len(syn.get(nm(t), ())) == 1 else None)
        if c and len(c) == 1:
            hit.setdefault(next(iter(c)), f)
    return hit


JKI_RANK = ("cluster in the field", "cluster in the laboratory", "full plant", "bunch")


def jki(G):
    by = {g["vivc"]: k for k, g in G.items()}
    out = {}
    for im in json.load(open(RAW / "vivc_allimages.json")):
        t = im["name"].replace("_", " ")
        m = re.match(r"VIVC(\d+) ", t)
        rank = next((i for i, w in enumerate(JKI_RANK) if w in t.lower()), None)
        if m and int(m.group(1)) in by and rank is not None:
            k = by[int(m.group(1))]
            if k not in out or rank < out[k][0]:
                out[k] = (rank, t)
    return {k: v[1] for k, v in out.items()}


GRAPEY = re.compile(r"\b(grapes?|veraison|véraison|grappolo|bunches|weintrauben|uvas?|raisins?|trauben?|grappes?|cluster|bunch|racimo|grappolo|berries|cépage|rebsorte|vitis|szőlő|weintraube)\b", re.I)
NOT_GRAPE = re.compile(r"\b(wine|vino|vin|wein|bottle|label|glass|winery|bodega|cellar|cantina|map|logo|stamp|leaf|leaves|blatt|vineyards?|landscape|church|castle|nebula|galaxy|vendanges|harvest|cueillette)\b", re.I)


def searched(G):
    """Commons full-text hits (grape_image_search.py): keep a title that names the variety and says it shows grapes."""
    f = RAW / "name_search.json"
    if not f.exists():
        return {}
    out = {}
    for k, titles in json.loads(f.read_text()).items():
        g = G.get(k)
        if not g or k in CAT_EXCLUDE:
            continue
        keys = {nm(g["display_name"]), nm(g["prime_name"])}
        for t in titles:
            tt = nm(t)
            if any(re.search(r"\b" + re.escape(x) + r"\b", tt) for x in keys if len(x) > 3) and GRAPEY.search(t) and not NOT_GRAPE.search(t):
                out[k] = t
                break
    return out


DRAWN = re.compile(r"viala|vermorel|ampelograph|ampélograph|drawing|plate|pomona|illustration|herbarium|catalogue|catalog|\bBHL|NYPL|\bpage\b|\bbook\b", re.I)
FRUIT = re.compile(r"\b(grapes?|veraison|véraison|grappolo|bunch(es)?|weintrauben?|trauben?|uvas?|raisins?|grappes?|cluster|racimo|berries)\b", re.I)
# Category picks reviewed by hand: the title names a family of varieties, not this one.
CAT_EXCLUDE = {"malvasia-22968": "'Malvasia' names a family of varieties", "terret-noir": "'Terret' could be Terret blanc, gris or noir"}
BITMAP = re.compile(r"\.(jpe?g|png|tiff?|webp)$", re.I)


def categorised(G):
    """Files in the variety's own Commons category (grape_image_search.py: the Wikidata P373 category, and categories
    found under Commons' grape-variety parent categories). Kept only when the title says it shows grapes (GRAPEY),
    is not a wine, label, leaf or landscape (NOT_GRAPE), is not a drawing or book page, names the variety itself and
    names no other variety in our list (a category can hold pictures of other grapes, festivals or vineyards)."""
    files = {}
    for fn in ("category_files.json", "variety_categories.json"):
        f = RAW / fn
        if not f.exists():
            continue
        for k, v in json.loads(f.read_text()).items():
            for t in (v if isinstance(v, list) else [x for xs in v.values() for x in xs]):
                files.setdefault(k, []).append(t)
    names = {k: {x for x in (nm(g["display_name"]), nm(g["prime_name"])) if len(x) > 4} for k, g in G.items()}
    allnames = {x for v in names.values() for x in v}
    out = {}
    for k, titles in files.items():
        if k not in G or k in CAT_EXCLUDE:
            continue
        own = names[k] | {nm(G[k]["display_name"]), nm(G[k]["prime_name"])}
        for t in dict.fromkeys(titles):
            tt = nm(t)
            if not BITMAP.search(t) or DRAWN.search(t) or not FRUIT.search(t) or NOT_GRAPE.search(t):
                continue
            others = [x for x in allnames if x not in own and not any(x in o for o in own) and re.search(r"\b" + re.escape(x) + r"\b", tt)]
            if others:
                continue
            if any(re.search(r"\b" + re.escape(x) + r"\b", tt) for x in own if len(x) > 3):
                out[k] = t
                break
    return out


# Lead images of the variety's Wikipedia articles (via Wikidata sitelinks; pipeline/raw/commons/wikipedia_pageimages.json).
# Reviewed one by one: kept only where the file shows grapes of that variety. Rejected: generic pictures reused across
# articles (e.g. "Carmenere grapes", "Riesling raisins"), maps, wines, bottles, leaves, landscapes and other varieties.
WP_ACCEPT = {"affenthaler", "alexandroouli", "bical", "blatina", "budai-zoeld", "castelao", "chelois", "donauveltliner",
             "gamba-rossa", "garnacha-peluda", "hibou-blanc", "kolor", "la-crescent", "lacrima", "mater-veltlinis",
             "morrastel-bouschet", "moreto", "nascetta", "oesterreichisch-weiss", "oraniensteiner", "prinzipal", "ramisco",
             "riesel", "saphira", "sarfeher", "sauvignon-gris", "silvaner-blau", "tauberschwarz", "torrontes-riojano",
             "trousseau-gris", "tsvetochnyi", "vilana"}


def wikipedia():
    f = RAW / "wikipedia_pageimages.json"
    return {k: v["file"].replace("_", " ") for k, v in json.loads(f.read_text()).items() if k in WP_ACCEPT} if f.exists() else {}


def imageinfo(files):
    """Commons imageinfo for files not yet in commons_imageinfo.json (batches of 50)."""
    import commons_api as C
    P = RAW / "commons_imageinfo.json"
    info = json.loads(P.read_text())
    todo = sorted({f for f in files if f not in info})
    for i in range(0, len(todo), 40):
        chunk = todo[i:i + 40]
        d = C.commons({"prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 960,
                       "titles": "|".join("File:" + f for f in chunk)})
        norm = {x["to"]: x["from"] for x in d["query"].get("normalized", [])}
        for pg in d["query"]["pages"].values():
            info[norm.get(pg["title"], pg["title"])[5:]] = (pg.get("imageinfo") or [None])[0]
        P.write_text(json.dumps(info, indent=0, ensure_ascii=False))
        print("imageinfo", i + len(chunk), "/", len(todo), flush=True)
    return info


def entry(ii, fname, kind_):
    em = ii.get("extmetadata", {})
    w = min(500, ii["width"])
    author = plain((em.get("Artist") or {}).get("value"))
    author = re.sub(r"^Please note:.*?below:\s*", "", author)[:160] or None
    return {"src": thumb(ii, 500), "src2x": thumb(ii, 960), "w": w, "h": round(ii["height"] * w / ii["width"]), "kind": kind_,
            "title": plain((em.get("ObjectName") or {}).get("value")) or fname.rsplit(".", 1)[0],
            "author": author, "licence": plain((em.get("LicenseShortName") or {}).get("value")),
            "licence_url": (em.get("LicenseUrl") or {}).get("value"), "source_url": ii.get("descriptionurl")}


def main():
    G = grapes()
    wd = {k: v for k, v in json.load(open(RAW / "grape_files.json")).items() if k in G and k not in EXCLUDE}
    J, Pl, S, W, K = jki(G), plates(G), searched(G), wikipedia(), categorised(G)
    Dr = {k: v for k, v in json.loads((RAW / "drawings.json").read_text()).items() if k in G} if (RAW / "drawings.json").exists() else {}
    info = imageinfo(set(wd.values()) | set(J.values()) | set(Pl.values()) | set(S.values()) | set(W.values()) | set(K.values())
                     | {v["file"] for v in Dr.values()})
    man, skipped, why = {}, {}, {}

    def usable(f):
        ii = info.get(f)
        if not ii:
            return None, "no Commons record"
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/tiff", "image/webp"):
            return None, "unsupported type"
        lic = plain((ii.get("extmetadata", {}).get("LicenseShortName") or {}).get("value"))
        if not FREE.match(lic):
            return None, "licence not free: " + lic
        return ii, None

    for k in sorted(G):
        cands = []
        if k in J: cands.append((J[k], "photo", "JKI reference collection photo (VIVC)"))
        if k in wd and kind(wd[k], (info.get(wd[k]) or {}).get("extmetadata", {})) == "photo": cands.append((wd[k], "photo", "Wikidata image"))
        if k in S: cands.append((S[k], "photo", "Commons search, title names the variety"))
        if k in K and kind(K[k], (info.get(K[k]) or {}).get("extmetadata", {})) == "photo": cands.append((K[k], "photo", "Commons category of the variety"))
        if k in W: cands.append((W[k], "illustration" if "Ampélographie" in W[k] else "photo", "Wikipedia article image"))
        if k in wd and kind(wd[k], (info.get(wd[k]) or {}).get("extmetadata", {})) == "illustration": cands.append((wd[k], "illustration", "Wikidata image"))
        if k in Pl: cands.append((Pl[k], "illustration", "Viala & Vermorel, Ampélographie"))
        if k in Dr: cands.append((Dr[k]["file"], "illustration", "Commons ampelography collection: " + Dr[k]["category"]))
        for f, kd, how in cands:
            if f.replace("_", " ") in REJECTED.get(k, {}):
                skipped[k] = "rejected on review: " + REJECTED[k][f.replace("_", " ")]
                continue
            kd = KIND_FIX.get(k, kd)
            ii, err = usable(f)
            if ii:
                man[k] = {**entry(ii, f, kd), "via": how}
                break
            skipped[k] = err
    MANIFEST.write_text(json.dumps(man, ensure_ascii=False, separators=(",", ":"), sort_keys=True))
    split_manifest()
    (RAW / "grape_images_skipped.json").write_text(json.dumps({**{k: "excluded: " + v for k, v in EXCLUDE.items()}, **{k: v for k, v in skipped.items() if k not in man}},
                                                              ensure_ascii=False, indent=1, sort_keys=True))
    from collections import Counter
    print("pictures:", len(man), "of", len(G), Counter(v["via"] for v in man.values()), Counter(v["kind"] for v in man.values()))


def bucket(gid):
    """Same rule as grapeBucket() in app/panel.js: first letter a-z, anything else '_'."""
    c = gid[:1]
    return c if "a" <= c <= "z" else "_"


def split_manifest():
    """The app loads one small file per first letter (data/web/grape_images/<letter>.json) instead of the whole
    manifest for one picture (audit item 12). grape_images.json stays as the full manifest for the pipeline."""
    man = json.loads(MANIFEST.read_text())
    out = MANIFEST.parent / "grape_images"
    out.mkdir(exist_ok=True)
    for f in out.glob("*.json"):
        f.unlink()
    parts = {}
    for k, v in man.items():
        parts.setdefault(bucket(k), {})[k] = v
    for b, d in parts.items():
        (out / f"{b}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":"), sort_keys=True))
    print("grape picture files:", len(parts))


if __name__ == "__main__":
    if "--split-only" in sys.argv:
        split_manifest()
    else:
        main()
