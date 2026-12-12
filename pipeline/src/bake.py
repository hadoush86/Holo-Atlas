"""Bake one region terrain tile: real elevation + true-colour imagery + soil + climate + stats.

Usage: .venv/bin/python pipeline/src/bake.py <region-id> [--max-px 1024]

Outputs data/tiles/<region-id>/:
  height.u16   same values as raw little-endian uint16 (row-major, north-up) for WebGL
  height.png   16-bit greyscale PNG, value = elevation in decimetres above `base_dm` (lossless; covers 6553 m relief)
  image.jpg    Sentinel-2 L2A true-colour median composite (growing season, least-cloudy scenes, SCL cloud mask)
  soil.png     SoilGrids WRB most-probable reference soil group, official ISRIC palette (RGBA, outside boundary transparent)
  mask.png     boundary mask (8-bit, 255 inside the appellation)
  meta.json    bounds, CRS, grid, exaggeration, base/sea level, sources, stats, climate, bake time (schema/tile-meta)
Data sources (all fetched live, nothing invented):
  Copernicus DEM GLO-30/GLO-90 (AWS Open Data), Sentinel-2 L2A collection 1 via Earth Search STAC (Element 84),
  ISRIC SoilGrids 2.0 (250 m), TerraClimate 1991-2020 (+ CHELSA V2.1 cross-check in complex terrain, see climate.py),
  OpenStreetMap landuse=vineyard parcels via Overpass API (main server, falling back to public mirrors; endpoint recorded).
"""
import argparse
import climate as climmod
import datetime as dt
import json
import math
import pathlib
import time

import numpy as np
import rasterio
import requests
from PIL import Image
from pyproj import CRS, Transformer
from pystac_client import Client
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import reproject
from shapely.geometry import shape, mapping
from shapely.ops import transform as shp_transform

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = ROOT / "pipeline" / "raw"
UA = {"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)"}
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MULTIRANGE="YES", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.vrt,.TIF", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2",
           VSI_CACHE="TRUE")
TODAY = dt.date.today().isoformat()

WRB = json.loads((RAW / "soilgrids" / "MostProbable.rat.json").read_text())
WRB_COLOURS = {}
for line in (RAW / "soilgrids" / "MostProbable.qml").read_text().splitlines():
    if "paletteEntry" in line:
        v = int(line.split('value="')[1].split('"')[0])
        c = line.split('color="')[1].split('"')[0]
        WRB_COLOURS[v] = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))

SRC = {
    "dem30": {"url": "https://registry.opendata.aws/copernicus-dem/", "title": "Copernicus DEM GLO-30 (COG, AWS Open Data)",
              "publisher": "European Space Agency / Copernicus; © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA",
              "tier": "official"},
    "dem90": {"url": "https://registry.opendata.aws/copernicus-dem/", "title": "Copernicus DEM GLO-90 (COG, AWS Open Data)",
              "publisher": "European Space Agency / Copernicus", "tier": "official"},
    "s2": {"url": "https://earth-search.aws.element84.com/v1/collections/sentinel-2-c1-l2a",
           "title": "Sentinel-2 L2A Collection 1 (Earth Search STAC, Element 84; COGs on AWS Open Data)",
           "publisher": "Contains modified Copernicus Sentinel data, ESA", "tier": "official"},
    "soil": {"url": "https://files.isric.org/soilgrids/latest/data/", "title": "SoilGrids 2.0 (250 m): WRB most probable RSG, clay, sand, silt, pH(H2O), SOC 0-30 cm",
             "publisher": "ISRIC - World Soil Information (CC BY 4.0); Poggio et al. 2021, SOIL 7:217-240", "tier": "scholarly"},
}


def src(k, note=None):
    s = dict(SRC[k], accessed=TODAY)
    if note:
        s["note"] = note
    return s


# ----------------------------------------------------------------------------------------- geometry / grid
def load_region(rid):
    r = json.loads((DATA / "regions" / f"{rid}.json").read_text())
    fc = json.loads((DATA / r["location"]["boundary_file"]).read_text())
    return r, shape(fc["features"][0]["geometry"])


def utm_crs(lon, lat):
    return CRS.from_epsg((32600 if lat >= 0 else 32700) + int((lon + 180) // 6) + 1)


def make_grid(geom_ll, max_px):
    c = geom_ll.representative_point()
    crs = utm_crs(c.x, c.y)
    fwd = Transformer.from_crs(4326, crs, always_xy=True).transform
    g = shp_transform(fwd, geom_ll)
    x0, y0, x1, y1 = g.bounds
    margin = max(2000.0, 0.08 * max(x1 - x0, y1 - y0))
    x0, y0, x1, y1 = x0 - margin, y0 - margin, x1 + margin, y1 + margin
    res = max(30.0, math.ceil(max(x1 - x0, y1 - y0) / max_px / 10) * 10)
    w, h = int(math.ceil((x1 - x0) / res)), int(math.ceil((y1 - y0) / res))
    tr = from_origin(x0, y1, res, res)
    inv = Transformer.from_crs(crs, 4326, always_xy=True).transform
    corners = [inv(x, y) for x, y in ((x0, y0), (x0, y1), (x1, y0), (x1, y1))]
    ll = (min(p[0] for p in corners), min(p[1] for p in corners), max(p[0] for p in corners), max(p[1] for p in corners))
    return {"crs": crs, "transform": tr, "width": w, "height": h, "res": res, "geom_utm": g, "bounds_ll": ll,
            "bounds_utm": (x0, y0, x0 + w * res, y1)}


# ----------------------------------------------------------------------------------------- DEM
def dem_tiles(ll, glo):
    lon0, lat0, lon1, lat1 = ll
    bucket, code = ("copernicus-dem-30m", "10") if glo == 30 else ("copernicus-dem-90m", "30")
    out = []
    for la in range(math.floor(lat0), math.floor(lat1) + 1):
        for lo in range(math.floor(lon0), math.floor(lon1) + 1):
            ns, ew = ("N" if la >= 0 else "S"), ("E" if lo >= 0 else "W")
            name = f"Copernicus_DSM_COG_{code}_{ns}{abs(la):02d}_00_{ew}{abs(lo):03d}_00_DEM"
            out.append((name, f"https://{bucket}.s3.amazonaws.com/{name}/{name}.tif"))
    return out


def bake_dem(grid):
    glo = 30 if grid["res"] < 90 else 90
    dst = np.full((grid["height"], grid["width"]), np.nan, dtype=np.float32)
    used, missing = [], []
    with rasterio.Env(**ENV):
        for name, url in dem_tiles(grid["bounds_ll"], glo):
            try:
                with rasterio.open("/vsicurl/" + url) as s:
                    tmp = np.full_like(dst, np.nan)
                    reproject(rasterio.band(s, 1), tmp, dst_transform=grid["transform"], dst_crs=grid["crs"],
                              resampling=Resampling.average if grid["res"] > 45 else Resampling.bilinear,
                              dst_nodata=np.nan)
                    m = np.isfinite(tmp)
                    dst[m] = tmp[m]
                    used.append(name)
            except rasterio.errors.RasterioIOError:
                missing.append(name)  # ocean tiles do not exist in the Copernicus DEM
        # GLO-30's public release leaves out some land tiles (e.g. Armenia, Azerbaijan and their borders); GLO-90 has them.
        # Fill only pixels still empty, so a missing 30 m tile over land never reads as sea level.
        if glo == 30 and missing:
            ninety = dict(dem_tiles(grid["bounds_ll"], 90))
            for name in list(missing):
                n90 = name.replace("_COG_10_", "_COG_30_")
                try:
                    with rasterio.open("/vsicurl/" + ninety[n90]) as s:
                        tmp = np.full_like(dst, np.nan)
                        reproject(rasterio.band(s, 1), tmp, dst_transform=grid["transform"], dst_crs=grid["crs"],
                                  resampling=Resampling.bilinear, dst_nodata=np.nan)
                        m = np.isfinite(tmp) & ~np.isfinite(dst)
                        dst[m] = tmp[m]
                        used.append(n90)
                        missing.remove(name)
                except (rasterio.errors.RasterioIOError, KeyError):
                    pass
    sea = ~np.isfinite(dst)
    dst[sea] = 0.0
    return dst, glo, used, missing, float(sea.mean())


# ----------------------------------------------------------------------------------------- Sentinel-2
def season(lat):
    """Growing-season months for the imagery search (vines in leaf)."""
    return (7, 8) if lat >= 0 else (1, 2)  # peak canopy, most consistent colour across tiles


def bake_imagery(grid, lat, img_px, per_tile_n=10, max_cloud=20):
    m0, m1 = season(lat)
    years = range(dt.date.today().year - 5, dt.date.today().year + (1 if lat < 0 else 0))
    cat = Client.open("https://earth-search.aws.element84.com/v1")
    items = []
    for y in years:
        last = {2: 28, 3: 31, 8: 31, 9: 30}[m1]
        rng = f"{y}-{m0:02d}-01/{y}-{m1:02d}-{last}"
        s = cat.search(collections=["sentinel-2-c1-l2a"], bbox=list(grid["bounds_ll"]), datetime=rng,
                       query={"eo:cloud_cover": {"lt": max_cloud}}, max_items=3000, limit=250)
        items += list(s.items())
    # least-cloudy scenes PER MGRS tile, so every tile touching the area is represented
    # Rank by cloud AND missing data: edge-of-swath slivers report low cloud (cloud % is over valid pixels only)
    # but cover little of their tile. Prefer near-complete scenes.
    def score(i):
        return i.properties.get("eo:cloud_cover", 100) + i.properties.get("s2:nodata_pixel_percentage", 100)
    items = [i for i in items if i.properties.get("s2:nodata_pixel_percentage", 100) <= 50]
    items.sort(key=score)
    by_tile = {}
    for it in items:
        t = it.properties.get("grid:code") or it.properties.get("s2:mgrs_tile") or it.id.split("_")[1]
        by_tile.setdefault(t, [])
        if len(by_tile[t]) < per_tile_n:
            by_tile[t].append(it)
    chosen = [it for lst in by_tile.values() for it in lst]
    f = min(2.0, img_px / max(grid["width"], grid["height"]))
    f = max(f, 1.0)
    w, h = int(grid["width"] * f), int(grid["height"] * f)
    res = grid["res"] / f
    tr = from_origin(grid["bounds_utm"][0], grid["bounds_utm"][3], res, res)
    # Stream each scene into an on-disk uint8 stack (0 = masked), then take the median strip by strip (low RAM).
    tmpdir = RAW / "bakecache" / "_s2tmp"
    tmpdir.mkdir(parents=True, exist_ok=True)
    import os
    stack_f = tmpdir / f"stack_{os.getpid()}.npy"   # one file per process: parallel workers must never share it
    mm = np.lib.format.open_memmap(stack_f, mode="w+", dtype=np.uint8, shape=(len(chosen), 3, h, w))
    n = 0
    with rasterio.Env(**ENV):
        for it in chosen:
            vis, scl = it.assets.get("visual"), it.assets.get("scl")
            if not vis or not scl:
                continue
            rgb = np.zeros((3, h, w), dtype=np.uint8)
            sc = np.zeros((h, w), dtype=np.uint8)
            try:
                with rasterio.open(vis.href) as s0:
                    ovs = s0.overviews(1)
                lvl = None
                for i, ov in enumerate(ovs):
                    if 10.0 * ov <= res * 0.75:
                        lvl = i
                with rasterio.open(vis.href, **({"overview_level": lvl} if lvl is not None else {})) as s:
                    for b in range(3):
                        reproject(rasterio.band(s, b + 1), rgb[b], dst_transform=tr, dst_crs=grid["crs"],
                                  resampling=Resampling.average, src_nodata=0, dst_nodata=0)
                with rasterio.open(scl.href) as s0:
                    ovs = s0.overviews(1)
                lvl = None
                for i, ov in enumerate(ovs):
                    if 20.0 * ov <= res * 0.75:
                        lvl = i
                with rasterio.open(scl.href, **({"overview_level": lvl} if lvl is not None else {})) as s:
                    reproject(rasterio.band(s, 1), sc, dst_transform=tr, dst_crs=grid["crs"],
                              resampling=Resampling.nearest, src_nodata=0, dst_nodata=0)
            except rasterio.errors.RasterioIOError:
                continue
            # SCL: 0 nodata, 1 saturated, 3 cloud shadow, 8/9 cloud, 10 cirrus
            bad = np.isin(sc, (0, 1, 3, 8, 9, 10)) | (rgb.sum(0) == 0)
            rgb = np.maximum(rgb, 1)  # reserve 0 for "masked"
            rgb[:, bad] = 0
            mm[n] = rgb
            n += 1
            del rgb, sc, bad
    if n == 0:
        raise RuntimeError("no Sentinel-2 scenes usable")
    comp = np.zeros((3, h, w), dtype=np.float32)
    strip = 256
    for y0 in range(0, h, strip):
        blk = mm[:n, :, y0:y0 + strip, :].astype(np.float32)
        blk[blk == 0] = np.nan
        with np.errstate(all="ignore"):
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                comp[:, y0:y0 + strip, :] = np.nanmedian(blk, axis=0)
    del mm
    stack_f.unlink(missing_ok=True)
    stack = range(n)
    holes = ~np.isfinite(comp).all(0)
    comp = np.nan_to_num(comp, nan=0.0)
    # colour balance: common percentile stretch (keeps hue), gentle gamma for soft, natural look
    valid = comp[:, ~holes]
    lo, hi = np.percentile(valid, 0.5), np.percentile(valid, 99.7)
    out = np.clip((comp - lo) / max(hi - lo, 1), 0, 1) ** 0.9
    img = (out * 255).astype(np.uint8).transpose(1, 2, 0)
    ids = [it.id for it in chosen]
    dates = sorted(it.datetime.date().isoformat() for it in chosen)
    return img, {"w": w, "h": h, "res_m": res, "scenes": ids, "mgrs_tiles": sorted(by_tile), "n_used": len(stack), "date_range": f"{dates[0]}/{dates[-1]}",
                 "months": f"{m0:02d}-{m1:02d}", "max_cloud_pct": max_cloud, "holes_pct": round(float(holes.mean()) * 100, 2),
                 "stretch": {"lo": float(lo), "hi": float(hi), "gamma": 0.9}}


# ----------------------------------------------------------------------------------------- Soil
SOIL_PROPS = {"clay": ("clay", 0.1, "%"), "sand": ("sand", 0.1, "%"), "silt": ("silt", 0.1, "%"),
              "phh2o": ("pH (H2O)", 0.1, "pH"), "soc": ("organic carbon", 0.1, "g/kg")}
DEPTHS = (("0-5cm", 5), ("5-15cm", 10), ("15-30cm", 15))


def soil_rasters(grid):
    """SoilGrids rasters on the tile grid: WRB class (uint8, 255 = none) and 0-30 cm depth-weighted properties."""
    base = "/vsicurl/https://files.isric.org/soilgrids/latest/data"
    wrb = np.full((grid["height"], grid["width"]), 255, dtype=np.uint8)
    props = {}
    with rasterio.Env(**ENV):
        with rasterio.open(f"{base}/wrb/MostProbable.vrt") as s:
            reproject(rasterio.band(s, 1), wrb, dst_transform=grid["transform"], dst_crs=grid["crs"],
                      resampling=Resampling.nearest, dst_nodata=255)
        for prop, (label, f, unit) in SOIL_PROPS.items():
            acc = np.zeros(wrb.shape, dtype=np.float64)
            wsum = np.zeros(wrb.shape, dtype=np.float64)
            for d, wgt in DEPTHS:
                a = np.full(wrb.shape, np.nan, dtype=np.float32)
                with rasterio.open(f"{base}/{prop}/{prop}_{d}_mean.vrt") as s:
                    reproject(rasterio.band(s, 1), a, dst_transform=grid["transform"], dst_crs=grid["crs"],
                              resampling=Resampling.bilinear, src_nodata=s.nodata if s.nodata is not None else -32768,
                              dst_nodata=np.nan)
                ok = np.isfinite(a) & (a > 0)
                acc[ok] += a[ok] * wgt
                wsum[ok] += wgt
            props[prop] = (np.where(wsum > 0, acc / np.maximum(wsum, 1e-9), np.nan) * f).astype(np.float32)
    return wrb, props


def soil_summary(wrb, props, mask):
    out = {}
    vals, counts = np.unique(wrb[mask & (wrb != 255)], return_counts=True)
    tot = counts.sum()
    out["wrb_shares"] = [{"class": WRB[str(int(v))], "share_pct": round(100 * c / tot, 1)}
                         for v, c in sorted(zip(vals, counts), key=lambda x: -x[1]) if str(int(v)) in WRB]
    for prop, (label, f, unit) in SOIL_PROPS.items():
        v = props[prop]
        sel = v[mask & np.isfinite(v)]
        out[prop] = ({"label": label, "unit": unit, "depth": "0-30 cm (depth-weighted)", "mean": round(float(sel.mean()), 1),
                      "p10": round(float(np.percentile(sel, 10)), 1), "p90": round(float(np.percentile(sel, 90)), 1)}
                     if sel.size else {"label": label, "value": None, "note": "no SoilGrids data in area"})
    return out


def soil_rgba(wrb, mask=None):
    rgba = np.zeros((*wrb.shape, 4), dtype=np.uint8)
    for v, col in WRB_COLOURS.items():
        m = wrb == v
        rgba[m, :3] = col
        rgba[m, 3] = 255
    if mask is not None:
        rgba[~mask, 3] = 0
    return rgba


def soil_legend(wrb):
    present = set(np.unique(wrb).tolist())
    return [{"class": WRB[str(v)], "color": "#%02x%02x%02x" % WRB_COLOURS[v]} for v in sorted(WRB_COLOURS) if v in present]


def bake_soil(grid, mask):
    wrb, props = soil_rasters(grid)
    out = soil_summary(wrb, props, mask)
    legend = [x for x in soil_legend(wrb) if any(x["class"] == w["class"] for w in out["wrb_shares"])]
    return soil_rgba(wrb, mask), out, legend


# ----------------------------------------------------------------------------------------- Vineyard parcels (OSM)
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]


def fetch_vineyards(bbox_ll, depth=0):
    """Split into quadrants on timeout (large regions), up to 3 levels; parcels are de-duplicated by geometry."""
    polys, info = _fetch_vineyards_once(bbox_ll)
    if polys is not None or depth >= 3:
        return polys, info
    w, s_, e, n = bbox_ll
    mx, my = (w + e) / 2, (s_ + n) / 2
    allp, seen, eps = [], set(), set()
    stamp = None
    for bb in ((w, s_, mx, my), (mx, s_, e, my), (w, my, mx, n), (mx, my, e, n)):
        p, i = fetch_vineyards(bb, depth + 1)
        if p is None:
            return None, i
        for g in p:
            k = g.wkb
            if k not in seen:
                seen.add(k)
                allp.append(g)
        eps.add(i.get("endpoint"))
        stamp = i.get("osm_timestamp") or stamp
    return allp, {"endpoint": ", ".join(sorted(e for e in eps if e)), "osm_timestamp": stamp, "features": len(allp),
                  "note": f"queried in sub-boxes (split depth {depth + 1})"}


def _fetch_vineyards_once(bbox_ll):
    """OSM landuse=vineyard polygons in the bbox. Tries the main Overpass server, then public mirrors of the same
    OSM database; the endpoint actually used is recorded. Data © OpenStreetMap contributors, ODbL 1.0."""
    from shapely.geometry import Polygon, LineString
    from shapely.ops import polygonize, unary_union
    w, s_, e, n = bbox_ll
    q = (f'[out:json][timeout:180];(way["landuse"="vineyard"]({s_},{w},{n},{e});'
         f'relation["landuse"="vineyard"]({s_},{w},{n},{e}););out geom;')
    last, js, ep = None, None, None
    for rnd in range(3):  # public Overpass servers are often busy (429/504): rotate and back off
        for ep in OVERPASS:
            try:
                r = requests.post(ep, data={"data": q}, headers=UA, timeout=240)
                if r.status_code == 200 and r.headers.get("content-type", "").startswith("application/json"):
                    js = r.json()
                    break
                last = f"{ep}: HTTP {r.status_code}"
            except (requests.RequestException, ValueError) as ex:
                last = f"{ep}: {type(ex).__name__}"
        if js is not None:
            break
        time.sleep(30 * (rnd + 1))
    if js is None:
        return None, {"error": last}
    polys = []
    for el in js["elements"]:
        if el["type"] == "way" and len(el.get("geometry", [])) >= 4:
            pts = [(g["lon"], g["lat"]) for g in el["geometry"]]
            if pts[0] == pts[-1]:
                pg = Polygon(pts)
                if pg.is_valid and pg.area > 0:
                    polys.append(pg)
        elif el["type"] == "relation":
            outer = [LineString([(g["lon"], g["lat"]) for g in m["geometry"]]) for m in el.get("members", [])
                     if m.get("role") == "outer" and m.get("geometry")]
            inner = [LineString([(g["lon"], g["lat"]) for g in m["geometry"]]) for m in el.get("members", [])
                     if m.get("role") == "inner" and m.get("geometry")]
            o = unary_union(list(polygonize(outer))) if outer else None
            if o is not None and not o.is_empty:
                if inner:
                    o = o.difference(unary_union(list(polygonize(inner))))
                polys.append(o)
    stamp = js.get("osm3s", {}).get("timestamp_osm_base")
    return polys, {"endpoint": ep, "osm_timestamp": stamp, "features": len(polys)}


# ----------------------------------------------------------------------------------------- stats
def _zstats(dem, slope, aspect, sel):
    z = dem[sel]
    flat = slope[sel] < 2
    asp = aspect[sel][~flat]
    names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    hist = np.bincount(((asp + 22.5) // 45).astype(int) % 8, minlength=8)
    return {"alt_min_m": round(float(z.min())), "alt_max_m": round(float(z.max())), "alt_mean_m": round(float(z.mean())),
            "alt_p10_m": round(float(np.percentile(z, 10))), "alt_p90_m": round(float(np.percentile(z, 90))),
            "slope_mean_deg": round(float(slope[sel].mean()), 1), "slope_p90_deg": round(float(np.percentile(slope[sel], 90)), 1),
            "aspect_main": names[int(hist.argmax())] if hist.sum() else None,
            "aspect_shares_pct": {k: round(100 * float(c) / max(hist.sum(), 1), 1) for k, c in zip(names, hist)},
            "flat_share_pct": round(100 * float(flat.mean()), 1)}


def terrain_stats(dem, mask, res):
    gy, gx = np.gradient(dem, res)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    aspect = (np.degrees(np.arctan2(-gx, gy)) + 360) % 360  # 0 = north-facing, clockwise; grid is north-up
    sel = mask & (dem > -100)
    z = dem[sel]
    flat = slope[sel] < 2
    asp = aspect[sel][~flat]
    names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    hist = np.bincount(((asp + 22.5) // 45).astype(int) % 8, minlength=8)
    return {"scope": "whole appellation area (no open vineyard-parcel layer available for this bake)",
            "alt_min_m": round(float(z.min())), "alt_max_m": round(float(z.max())), "alt_mean_m": round(float(z.mean())),
            "alt_p10_m": round(float(np.percentile(z, 10))), "alt_p90_m": round(float(np.percentile(z, 90))),
            "slope_mean_deg": round(float(slope[sel].mean()), 1),
            "slope_p90_deg": round(float(np.percentile(slope[sel], 90)), 1),
            "aspect_main": names[int(hist.argmax())] if hist.sum() else None,
            "aspect_shares_pct": {n: round(100 * float(c) / max(hist.sum(), 1), 1) for n, c in zip(names, hist)},
            "flat_share_pct": round(100 * float(flat.mean()), 1),
            "vineyard": {"value": None, "note": "Vineyard-only altitude/slope/aspect need a vineyard parcel layer "
                         "(OSM landuse=vineyard via Overpass, CORINE 221); both hosts were unreachable at bake time."}}, slope


def aspect_arr(dem, res):
    gy, gx = np.gradient(dem, res)
    return (np.degrees(np.arctan2(-gx, gy)) + 360) % 360


def _vy_to_json(polys, info):
    return {"polys": [mapping(p) for p in polys] if polys else [], "info": info}


def save_vineyards(out, polys, geom):
    """Vineyard overlay as GeoJSON (parcels intersecting the appellation, simplified ~5 m)."""
    feats = []
    for g in polys:
        pg = shape(g)
        if pg.intersects(geom):
            pg = pg.simplify(0.00005, preserve_topology=True)
            feats.append({"type": "Feature", "properties": {}, "geometry": mapping(pg)})
    (out / "vineyards.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats,
        "attribution": "© OpenStreetMap contributors, ODbL 1.0"}, separators=(",", ":")))


# ----------------------------------------------------------------------------------------- main
def choose_exaggeration(relief_m, span_m):
    ratio = relief_m / span_m
    for lim, ex in ((0.01, 3.0), (0.03, 2.0), (0.08, 1.5)):
        if ratio < lim:
            return ex
    return 1.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("region")
    ap.add_argument("--max-px", type=int, default=2048)
    ap.add_argument("--img-px", type=int, default=4096)
    ap.add_argument("--redo", default="", help="comma list of stages to recompute: dem,imagery,soil,climate (default: reuse cache)")
    a = ap.parse_args()
    redo = set(filter(None, a.redo.split(",")))
    cache = RAW / "bakecache" / a.region
    cache.mkdir(parents=True, exist_ok=True)

    def cached(stage, fn, kind="json"):
        f = cache / f"{stage}.{ 'npz' if kind == 'npz' else 'json'}"
        if f.exists() and stage not in redo:
            if kind == "npz":
                z = np.load(f, allow_pickle=True)
                return tuple(z[k].item() if z[k].dtype == object and z[k].shape == () else z[k] for k in z.files)
            return json.loads(f.read_text())
        res = fn()
        if kind == "npz":
            np.savez_compressed(f, *[np.asarray(x, dtype=object) if not isinstance(x, np.ndarray) else x for x in res])
        else:
            f.write_text(json.dumps(res, ensure_ascii=False))
        return res
    t0 = time.time()
    region, geom = load_region(a.region)
    grid = make_grid(geom, a.max_px)
    out = DATA / "tiles" / a.region
    out.mkdir(parents=True, exist_ok=True)
    print(f"[{a.region}] grid {grid['width']}x{grid['height']} @ {grid['res']} m, {grid['crs'].to_string()}", flush=True)

    mask = rasterize([(mapping(grid["geom_utm"]), 1)], out_shape=(grid["height"], grid["width"]),
                     transform=grid["transform"], fill=0, dtype=np.uint8).astype(bool)
    Image.fromarray((mask * 255).astype(np.uint8)).save(out / "mask.png", optimize=True)

    dem, glo, used, missing, sea_frac = cached("dem", lambda: bake_dem(grid), "npz")
    glo, used, missing, sea_frac = int(glo), list(used), list(missing), float(sea_frac)
    base_dm = int(math.floor(dem.min() * 10))
    enc = np.clip(np.round(dem * 10) - base_dm, 0, 65535).astype(np.uint16)
    Image.fromarray(enc).save(out / "height.png", optimize=True)
    enc.astype("<u2").tofile(out / "height.u16")  # raw little-endian for the web app (canvas decodes PNG to 8-bit)
    print(f"  DEM GLO-{glo}: {len(used)} tiles, z {dem.min():.0f}..{dem.max():.0f} m", flush=True)

    stats, slope = terrain_stats(dem, mask, grid["res"])
    stats.pop("vineyard", None)
    c = geom.representative_point()
    img, imeta = cached("imagery", lambda: bake_imagery(grid, c.y, a.img_px), "npz")
    imeta = dict(imeta)
    Image.fromarray(img).save(out / "image.jpg", quality=86, optimize=True, progressive=True)
    print(f"  Sentinel-2: {imeta['n_used']} scenes {imeta['date_range']}, holes {imeta['holes_pct']} %", flush=True)

    soil_rgba, soil, legend = cached("soil", lambda: bake_soil(grid, mask), "npz")
    soil, legend = dict(soil), list(legend)
    Image.fromarray(soil_rgba).save(out / "soil.png", optimize=True)
    print(f"  SoilGrids: {soil['wrb_shares'][:3]}", flush=True)

    # Vineyard parcels (OSM). If enough parcels exist inside the appellation they define the climate weighting and
    # the vineyard statistics; otherwise fall back to the lowest elevation quartile ('viticultural band').
    vy = cached("vineyards", lambda: _vy_to_json(*fetch_vineyards(tuple(geom.bounds))))
    vmask = np.zeros_like(mask)
    vy_info = vy["info"]
    if vy.get("polys"):
        fwd = Transformer.from_crs(4326, grid["crs"], always_xy=True).transform
        shapes = [(mapping(shp_transform(fwd, shape(g))), 1) for g in vy["polys"]]
        vmask = rasterize(shapes, out_shape=mask.shape, transform=grid["transform"], fill=0, dtype=np.uint8,
                          all_touched=True).astype(bool) & mask
        save_vineyards(out, vy["polys"], geom)
        Image.fromarray((vmask * 255).astype(np.uint8)).save(out / "vineyards.png", optimize=True)
    vy_info["cells_in_appellation"] = int(vmask.sum())
    vy_info["area_in_appellation_ha_raster"] = round(float(vmask.sum()) * grid["res"] ** 2 / 1e4)
    if vmask.sum() >= 20:
        stats["vineyard"] = {"scope": "OSM landuse=vineyard parcels inside the appellation, rasterised at the tile grid "
                             f"({grid['res']} m, all-touched; small parcels are over-represented in area)",
                             **_zstats(dem, slope, aspect_arr(dem, grid["res"]), vmask), "osm": vy_info}
        stats["scope"] = "whole appellation area; vineyard-only values under 'vineyard'"
        band, band_kind = vmask, "OSM vineyard parcels"
    else:
        stats["vineyard"] = {"value": None, "note": f"Too few OSM vineyard parcels in the appellation ({int(vmask.sum())} cells); "
                             "vineyard statistics not computed.", "osm": vy_info}
        band, band_kind = mask & (dem <= np.percentile(dem[mask], 25)), "lowest elevation quartile of the appellation"
    bbox_ll = tuple(geom.bounds)
    tc = cached("climate_terraclimate", lambda: climmod.terraclimate(band, grid, c.y, bbox_ll))
    relief = stats["alt_p90_m"] - stats["alt_p10_m"]
    complex_terrain = relief >= 400
    ch = cached("climate_chelsa", lambda: climmod.chelsa(band, grid, c.y, bbox_ll)) if complex_terrain else None
    era = None
    if (cache / "climate.json").exists():  # earlier ERA5-Land daily run (trial regions only)
        era = json.loads((cache / "climate.json").read_text())
    clim = {
        "dataset": "TerraClimate monthly 1991-2020 (1/24 deg, ~4 km), area-weighted over the viticultural band",
        "period": "1991-2020",
        **{k: tc[k] for k in ("gst_c", "gdd_winkler", "huglin", "rain_annual_mm", "rain_gs_mm", "koppen")},
        "interannual_sd": {k: tc[k + "_sd"] for k in ("gst_c", "gdd_winkler", "huglin", "rain_annual_mm", "rain_gs_mm")},
        "monthly_tmean_c": tc["monthly_tmean_c"], "monthly_precip_mm": tc["monthly_precip_mm"],
        "method": {"daily_mean": "monthly (Tmax+Tmin)/2", "growing_season": "Apr-Oct" if c.y >= 0 else "Oct-Apr",
                   "gdd": "Winkler, monthly method: sum of max(Tmean-10,0) x days over the growing season "
                          "(slightly lower than daily-data GDD in shoulder months)",
                   "huglin": "Huglin, monthly method with latitude coefficient K", "koppen": "Peel et al. 2007",
                   "weighting": f"{band_kind} ({int(dem[band].min())}-{int(dem[band].max())} m); climate cells weighted "
                                "by their cover of this mask"},
        "cells": tc["cells"],
        "sources": [climmod.src("terraclimate")],
    }
    review = {"status": "unvalidated", "notes": []}
    if ch:
        diffs, flags = climmod.compare(tc, ch)
        clim["cross_check"] = {"dataset": "CHELSA V2.1 1981-2010 (30 arc-s, ~1 km)", "reason": f"complex terrain: "
                               f"p10-p90 altitude range {relief} m >= 400 m", **{k: ch[k] for k in
                               ("gst_c", "gdd_winkler", "huglin", "rain_annual_mm", "rain_gs_mm", "koppen", "cells")},
                               "relative_diff_pct": diffs, "flags": flags, "sources": [climmod.src("chelsa")]}
        review["notes"] += flags
        review["status"] = "disagreement" if flags else "cross_checked_agree"
    if era:  # earlier trial run: ERA5-Land temperature + ERA5 precipitation via Open-Meteo (kept for comparison only)
        clim["comparison_era5"] = {k: era.get(k) for k in ("dataset", "gst_c", "gdd_winkler", "huglin", "rain_annual_mm",
                                                          "rain_gs_mm", "koppen", "points", "sources")}
    clim["review"] = review
    print(f"  Climate (TerraClimate): GST {clim['gst_c']} °C, GDD {clim['gdd_winkler']}, HI {clim['huglin']}, "
          f"rain {clim['rain_annual_mm']} mm, {clim['koppen']}" + (f" | CHELSA: GDD {ch['gdd_winkler']}, HI {ch['huglin']}, "
          f"rain {ch['rain_annual_mm']} mm, flags {review['notes']}" if ch else ""), flush=True)

    span = max(grid["width"], grid["height"]) * grid["res"]
    ex = choose_exaggeration(float(dem.max() - dem.min()), span)
    meta = {
        "region": a.region,
        "bounds": [round(x, 6) for x in grid["bounds_ll"]],
        "crs": grid["crs"].to_string(),
        "bounds_utm": [round(x, 1) for x in grid["bounds_utm"]],
        "grid": {"width": grid["width"], "height": grid["height"], "res_m": grid["res"]},
        "exaggeration": ex,
        "elevation_encoding": "uint16-decimetres-above-base",
        "base_dm": base_dm,
        "sea_level_dm": -base_dm,
        "z_range_m": [round(float(dem.min()), 1), round(float(dem.max()), 1)],
        "dem": {"product": f"Copernicus GLO-{glo}", "tiles": used, "absent_tiles_ocean": missing,
                "sea_fill_pct": round(sea_frac * 100, 2)},
        "imagery": {"product": "Sentinel-2 L2A", "collection": "sentinel-2-c1-l2a", "file": "image.jpg",
                    "composite": "per-pixel median of SCL-masked TCI (visual) scenes, common percentile stretch",
                    **imeta},
        "soil": {"file": "soil.png", "legend": legend, "summary": soil, "resolution_m": 250},
        "climate": clim,
        "elevation_stats": stats,
        "files": {"height": "height.png", "height_raw": "height.u16", "image": "image.jpg", "soil": "soil.png", "mask": "mask.png",
                  **({"vineyards": "vineyards.geojson", "vineyards_mask": "vineyards.png"}
                     if (out / "vineyards.png").exists() else {})},
        "baked_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "bake_seconds": round(time.time() - t0),
        "sources": [src(f"dem{glo}"), src("s2", f"Scenes: {', '.join(imeta['scenes'])}"), src("soil"),
                    climmod.src("terraclimate"), *( [climmod.src("chelsa")] if ch else [] ),
                    *([{"url": "https://www.openstreetmap.org/copyright", "title": "OpenStreetMap landuse=vineyard via Overpass API "
                        f"({vy_info.get('endpoint')}), data as of {vy_info.get('osm_timestamp')}",
                        "publisher": "© OpenStreetMap contributors (ODbL 1.0)", "accessed": TODAY, "tier": "secondary"}]
                      if vy_info.get("endpoint") else []),
                    *region["location"]["sources"]],
    }
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"  done in {meta['bake_seconds']} s -> {out}", flush=True)


if __name__ == "__main__":
    main()
