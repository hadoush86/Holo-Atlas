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


def main():
    files = json.load(open(RAW / "grape_files.json"))
    info = json.load(open(RAW / "commons_imageinfo.json"))
    man, skipped = {}, {}
    for gid, fname in sorted(files.items()):
        ii = info.get(fname)
        if gid in EXCLUDE:
            skipped[gid] = "excluded: " + EXCLUDE[gid]
            continue
        if not ii:
            skipped[gid] = "no Commons record"
            continue
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/tiff", "image/webp"):
            skipped[gid] = "unsupported type " + str(ii.get("mime"))
            continue
        em = ii.get("extmetadata", {})
        lic = plain((em.get("LicenseShortName") or {}).get("value"))
        if not FREE.match(lic):
            skipped[gid] = "licence not free: " + lic
            continue
        w = min(500, ii["width"])
        man[gid] = {
            "src": thumb(ii, 500), "src2x": thumb(ii, 960), "w": w, "h": round(ii["height"] * w / ii["width"]),
            "kind": kind(fname, em),
            "title": plain((em.get("ObjectName") or {}).get("value")) or fname.rsplit(".", 1)[0],
            "author": plain((em.get("Artist") or {}).get("value"))[:160] or None,
            "licence": lic, "licence_url": (em.get("LicenseUrl") or {}).get("value"),
            "source_url": ii.get("descriptionurl"),
        }
    MANIFEST.write_text(json.dumps(man, ensure_ascii=False, separators=(",", ":"), sort_keys=True))
    (RAW / "grape_images_skipped.json").write_text(json.dumps(skipped, ensure_ascii=False, indent=1, sort_keys=True))
    print("pictures:", len(man), "skipped:", len(skipped), {k: sum(1 for v in man.values() if v["kind"] == k) for k in ("photo", "illustration")})


if __name__ == "__main__":
    main()
