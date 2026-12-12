"""Build the web app's static data under data/web/ (small, mobile-friendly derivatives).

- globe/bmng-july-{4096,2048}.jpg  NASA Blue Marble Next Generation, true colour, July 2004 (public domain).
- countries.geojson   in-scope countries only (simplified Natural Earth 10m), with status. Excluded countries
                      (US, ES, AU, IL) are not drawn or listed at all.
- regions.json        one record per region: id, names, country, level, centroid, bbox, tile flag.
- search.json         countries, regions (local, translit, alt names) and grapes (display + searchable VIVC synonyms).
- tiles/<id>/         web tiles: height.webp (lossless, exact; encoding in tile_codec.py), image.webp, soil.png,
                      mask.png, vineyards.png, meta.json (trimmed). Max 2048 px heights and imagery.
"""
import json
import pathlib
import shutil
import sys
import unicodedata

import numpy as np
import requests
import shapefile
import yaml
from PIL import Image
from shapely.geometry import mapping, shape

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import tile_codec  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
WEB = DATA / "web"
RAW = ROOT / "pipeline" / "raw"
UA = {"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)"}
BMNG = ("https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-base/july/"
        "world.200407.3x5400x2700.jpg")
CFG = yaml.safe_load((ROOT / "pipeline" / "config" / "countries.yaml").read_text())
EXCL = set(CFG["excluded"]) | set(CFG["excluded_territories"])


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join("".join(c if c.isalnum() else " " for c in s).split())


def globe():
    d = WEB / "globe"
    d.mkdir(parents=True, exist_ok=True)
    raw = RAW / "bmng_july_5400.jpg"
    if not raw.exists():
        r = requests.get(BMNG, headers=UA, timeout=300)
        r.raise_for_status()
        raw.write_bytes(r.content)
    im = Image.open(raw).convert("RGB")
    for w in (4096, 2048):
        im.resize((w, w // 2), Image.LANCZOS).save(d / f"bmng-july-{w}.jpg", quality=86, optimize=True, progressive=True)
    (d / "SOURCE.json").write_text(json.dumps({"url": BMNG, "title": "Blue Marble: Next Generation, July 2004 (true colour)",
        "publisher": "NASA Earth Observatory (Reto Stöckli), public domain"}, indent=1))


NO_WINE = ("viticulture_only", "historical_wine")  # no current wine production: kept in data/countries.json, left out of the app


def countries():
    cs = {c["iso2"]: c for c in json.loads((DATA / "countries.json").read_text()) if c["status"] not in NO_WINE}
    r = shapefile.Reader(str(RAW / "ne" / "ne_10m_admin_0_countries.shp"))
    feats, geoms, lab = [], {}, {}
    for sr in r.iterShapeRecords():
        d = sr.record.as_dict()
        iso = d["ISO_A2_EH"] if d["ISO_A2_EH"] not in ("-99", None) else d["ISO_A2"]
        if iso in EXCL or iso not in cs:
            continue
        g = shape(sr.shape.__geo_interface__).buffer(0)
        if iso not in lab or g.area > lab[iso][0]:  # Natural Earth label point and rank of the main record
            lab[iso] = (g.area, round(d["LABEL_X"], 2), round(d["LABEL_Y"], 2), d["LABELRANK"])
        geoms[iso] = geoms[iso].union(g) if iso in geoms else g
    for iso, g in geoms.items():
        c = cs[iso]
        g = g.simplify(0.03, preserve_topology=True)
        feats.append({"type": "Feature", "properties": {"iso": iso, "name": c["name"]["en"], "local": c["name"]["local"],
                      "status": c["status"], "lbl": list(lab[iso][1:])}, "geometry": json.loads(json.dumps(mapping(g)), parse_float=lambda x: round(float(x), 3))})
    missing = sorted(set(cs) - set(geoms))
    (WEB / "countries.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats,
        "attribution": "Natural Earth (public domain)", "no_polygon": missing}, separators=(",", ":"), ensure_ascii=False))
    out = []
    for iso, c in sorted(cs.items()):
        out.append({"iso": iso, "name": c["name"]["en"], "local": c["name"]["local"], "status": c["status"],
                    "world": c["world"], "note": c.get("status_note"), "political_note": c.get("political_note"),
                    "overseas_of": c.get("overseas_of"), "register": c["region_register"],
                    "oiv": c["oiv"], "sources": c["sources"]})
    (WEB / "countries.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print("countries:", len(feats), "polygons; without NE polygon:", missing)
    countries_q()


def countries_q():
    """countries.q.json: the same outlines as countries.geojson, as integer deltas in thousandths of a degree (the
    geojson already rounds to 3 decimals, so this is exact). About 40 % smaller gzipped (audit item 12); the app
    decodes it in globe.js (decodeCountries)."""
    g = json.loads((WEB / "countries.geojson").read_text())

    def enc(ring):
        out, px, py = [], 0, 0
        for x, y in ring:
            ix, iy = round(x * 1000), round(y * 1000)
            out += [ix - px, iy - py]
            px, py = ix, iy
        return out
    feats = []
    for f in g["features"]:
        gm = f["geometry"]
        polys = gm["coordinates"] if gm["type"] == "MultiPolygon" else [gm["coordinates"]]
        feats.append({"p": f["properties"], "g": [[enc(r) for r in poly] for poly in polys]})
    (WEB / "countries.q.json").write_text(json.dumps({"q": 1000, "f": feats, "attribution": g.get("attribution"),
                                                      "no_polygon": g.get("no_polygon")}, separators=(",", ":"), ensure_ascii=False))


def regions():
    built = {p.name for p in (WEB / "tiles").iterdir() if (p / "meta.json").exists()} if (WEB / "tiles").exists() else set()
    tile_of = {}
    plan = json.loads((DATA / "tiles_plan.json").read_text()) if (DATA / "tiles_plan.json").exists() else []
    for t in plan:
        if t["id"] in built:
            for m in t["members"]:
                tile_of[m] = t["id"]
    for tid in sorted(built):  # members listed in the tile itself (incl. regions added to a built tile by reuse_tiles.py)
        for m in json.loads((WEB / "tiles" / tid / "meta.json").read_text()).get("members", {}):
            tile_of.setdefault(m, tid)
    for tid in built:  # single-region trial tiles
        tile_of.setdefault(tid, tid)
    out = []
    for f in sorted((DATA / "regions").glob("*.json")):
        if f.name == "index.json":
            continue
        r = json.loads(f.read_text())
        if r["country"] in EXCL:
            continue
        loc = r.get("location") or {}
        out.append({"id": r["id"], "local": r["name"]["local"], "en": r["name"].get("en"), "tr": r["name"].get("translit"),
                    "alt": r["name"].get("alt"), "c": r["country"], "lvl": r["classification"]["level"],
                    "eu": r["classification"].get("eu_type"), "st": r["classification"]["status"],
                    "parent": r.get("parent"), "kids": r.get("children") or [],
                    "xy": loc.get("centroid"), "bbox": loc.get("bbox"), "bsrc": loc.get("boundary_source_tier"),
                    "tile": tile_of.get(r["id"])})
    (WEB / "regions.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print("regions:", len(out), "with centroid:", sum(1 for x in out if x["xy"]), "with tile:", sum(1 for x in out if x["tile"]))
    return out


def search(regs):
    items = []
    for c in json.loads((WEB / "countries.json").read_text()):
        keys = {norm(c["name"]), *(norm(x) for x in c["local"].split(" / "))}
        items.append({"k": "country", "id": c["iso"], "t": c["name"], "s": c["local"], "n": sorted(keys)})
    cname = {c["iso"]: c["name"] for c in json.loads((WEB / "countries.json").read_text())}
    for r in regs:
        names = [r["local"], r.get("en"), r.get("tr"), *(r.get("alt") or [])]
        keys = {norm(x) for x in names if x}
        items.append({"k": "region", "id": r["id"], "t": r.get("tr") or r["local"],
                      "s": f"{r['lvl']} · {cname.get(r['c'], r['c'])}" + (f" · {r['local']}" if r.get("tr") else ""),
                      "n": sorted(keys)})
    for g in json.loads((DATA / "grapes" / "index.json").read_text()):
        keys = {norm(g["name"]), norm(g["prime"]), *(norm(s) for s in g["syn"])}
        origin = (g["origin"] or "").title()
        items.append({"k": "grape", "id": g["id"], "t": g["name"], "s": f"grape · {g['colour'] or '?'} · {origin}".strip(" ·"),
                      "n": sorted(k for k in keys if k), "w": g.get("n_regions", 0)})
    (WEB / "search.json").write_text(json.dumps(items, ensure_ascii=False, separators=(",", ":")))
    print("search items:", len(items), "keys:", sum(len(i["n"]) for i in items))


def grapes():
    """Compact grape lookup for the app: id -> display name, colour, number of linked regions."""
    out = {g["id"]: [g["name"], g["colour"], g.get("n_regions", 0)]
           for g in json.loads((DATA / "grapes" / "index.json").read_text())}
    (WEB / "grapes.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print("grapes:", len(out))


CAT_FIX = {"Liquer Wine": "Liqueur Wine", "Wine From Overripe Grapes": "Wine Of Overripe Grapes"}
SKIN = {"blanc": "white", "noir": "black", "rouge": "black", "rose": "grey/pink", "gris": "grey/pink"}


def facets(regs):
    """Per-region filter facets. Only values that exist in the data: climate, soil and altitude
    come from baked terrain tiles (TerraClimate / SoilGrids / Copernicus DEM); grape lists from
    the product specifications. Absent = not yet known (never guessed)."""
    world = {c["iso"]: c.get("world") for c in json.loads((WEB / "countries.json").read_text())}
    gcol = {g["id"]: SKIN.get(g["colour"]) for g in json.loads((DATA / "grapes" / "index.json").read_text())}
    members = {}
    for mf in (WEB / "tiles").glob("*/meta.json"):
        for rid, mv in json.loads(mf.read_text()).get("members", {}).items():
            members[rid] = mv
    out = {}
    for r in regs:
        rec = json.loads((DATA / "regions" / f"{r['id']}.json").read_text())
        f = {"lvl": r["lvl"], "w": world.get(r["c"])}
        gl = (rec.get("grapes") or {}).get("permitted") or []
        if gl:
            f["g"] = gl
            f["sk"] = sorted({gcol[g] for g in gl if gcol.get(g)})
        cats = sorted({CAT_FIX.get(x, x) for x in ((rec.get("styles") or {}).get("eu_categories") or [])})
        if cats:
            f["cat"] = cats
        cols = (rec.get("styles") or {}).get("colours")
        if cols:
            f["col"] = cols
        m = members.get(r["id"])
        if m:
            cl = m.get("climate") or {}
            for k, src in (("gdd", "gdd_winkler"), ("hi", "huglin"), ("gst", "gst_c"), ("rain", "rain_annual_mm"), ("kop", "koppen")):
                if cl.get(src) is not None:
                    f[k] = cl[src]
            es = m.get("elevation_stats") or {}
            v = es.get("vineyard") or {}
            if v.get("alt_mean_m") is not None:
                f["alt"], f["alt_src"] = v["alt_mean_m"], "vineyards"
                f["slope"] = v.get("slope_mean_deg")
            elif es.get("alt_mean_m") is not None:
                f["alt"], f["alt_src"] = es["alt_mean_m"], "area"
                f["slope"] = es.get("slope_mean_deg")
            sh = (m.get("soil_summary") or {}).get("wrb_shares") or []
            if sh and sh[0].get("share_pct"):
                f["soil"] = sh[0]["class"]
        out[r["id"]] = f
    (WEB / "facets.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print("facets:", len(out), "with climate:", sum(1 for x in out.values() if "gdd" in x),
          "with grapes:", sum(1 for x in out.values() if "g" in x))


def tiles():
    for d in sorted((DATA / "tiles").iterdir()):
        if not (d / "meta.json").exists():
            continue
        m = json.loads((d / "meta.json").read_text())
        o = WEB / "tiles" / d.name
        if o.exists():
            shutil.rmtree(o)
        o.mkdir(parents=True)
        h = np.array(Image.open(d / "height.png")).astype(np.uint16)
        H, W = h.shape
        f = min(1.0, 2048 / max(H, W))
        if f < 1:
            # average in float metres, then re-encode (keeps relief honest at lower resolution)
            hw, hh = max(2, round(W * f)), max(2, round(H * f))
            h = np.array(Image.fromarray(h.astype(np.float32), mode="F").resize((hw, hh), Image.BOX))
            h = np.clip(np.round(h), 0, 65535).astype(np.uint16)
        rgb = np.zeros((*h.shape, 3), dtype=np.uint8)
        rgb[..., 0] = h >> 8
        rgb[..., 1] = h & 255
        Image.fromarray(rgb, "RGB").save(o / "height.webp", lossless=True, method=6, quality=100)
        im = Image.open(d / "image.jpg").convert("RGB")
        fi = min(1.0, 2048 / max(im.size))
        if fi < 1:
            im = im.resize((round(im.width * fi), round(im.height * fi)), Image.LANCZOS)
        im.save(o / "image.webp", quality=80, method=6)
        for name, mx in (("soil.png", 1024), ("vineyards.png", 2048)):
            if (d / name).exists():
                x = Image.open(d / name)
                fx = min(1.0, mx / max(x.size))
                if fx < 1:
                    x = x.resize((round(x.width * fx), round(x.height * fx)), Image.NEAREST)
                x.save(o / name, optimize=True)
        wm = {k: m[k] for k in ("bounds", "crs", "bounds_utm", "exaggeration", "base_dm", "sea_level_dm",
                                "z_range_m", "dem", "baked_at", "sources")}
        wm["imagery"] = {k: m["imagery"][k] for k in ("product", "date_range", "n_used", "mgrs_tiles", "composite")}
        wm["soil"] = {"legend": m["soil"]["legend"]}
        wm["tile"] = m["region"]
        wm["members"] = {m["region"]: {"climate": m["climate"], "elevation_stats": m["elevation_stats"],
                                       "soil_summary": m["soil"]["summary"]}}
        wm["grid"] = {"width": int(h.shape[1]), "height": int(h.shape[0]),
                      "res_m": round((m["bounds_utm"][2] - m["bounds_utm"][0]) / h.shape[1], 2)}
        wm["height_encoding"] = "lossless WebP RGB: value = R*256 + G (decimetres above base_dm)"
        wm["height_step_dm"] = 1
        wm["files"] = {"height": "height.webp", "image": "image.webp", "soil": "soil.png",
                       **({"vineyards": "vineyards.png"} if (o / "vineyards.png").exists() else {})}
        (o / "meta.json").write_text(json.dumps(wm, ensure_ascii=False, separators=(",", ":")))
        tile_codec.repack_tile(o)  # exact MED-predictor heights and palette layers (same pixels, smaller files)
        size = sum(p.stat().st_size for p in o.iterdir()) / 1e6
        print(f"web tile {d.name}: {wm['grid']['width']}x{wm['grid']['height']} @ {wm['grid']['res_m']} m, {size:.1f} MB")


if __name__ == "__main__":
    WEB.mkdir(parents=True, exist_ok=True)
    globe()
    countries()
    regs = regions()
    search(regs)
    grapes()
    facets(regs)
    if "--no-tiles" not in __import__("sys").argv:
        tiles()
