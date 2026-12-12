"""Batch-bake shared terrain tiles from data/tiles_plan.json (resumable; skips finished tiles).

Per tile, fetched once: Copernicus DEM, Sentinel-2 composite, SoilGrids rasters, OSM vineyard parcels,
TerraClimate grid (+ CHELSA when any member is in complex terrain).
Per member appellation (its own official/reconstructed boundary): terrain + vineyard statistics, soil summary,
climate indices weighted over its vineyard parcels (or its lowest elevation quartile when OSM has too few parcels).
Writes the web tile directly to data/web/tiles/<tile-id>/ (height.webp, image.webp, soil.png, vineyards.png, meta.json).

Usage: .venv/bin/python pipeline/src/bake_tiles.py [--max-px 1024] [--limit N] [--only TILE_ID ...]
"""
import argparse
import datetime as dt
import json
import pathlib
import shutil
import sys
import time
import traceback
import warnings

warnings.filterwarnings('ignore', category=DeprecationWarning)

import numpy as np
from PIL import Image
from pyproj import Transformer
from rasterio.features import rasterize
from shapely.geometry import mapping, shape
from shapely.ops import transform as shp_transform, unary_union

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bake as B  # noqa: E402
import climate as C  # noqa: E402
import tile_codec as TC  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
WEB = DATA / "web" / "tiles"
RAW = ROOT / "pipeline" / "raw"
LOG = ROOT / "pipeline" / "bake_log.jsonl"
TODAY = time.strftime("%Y-%m-%d")
HEIGHT_STEP_DM = 10


def member_geoms(ids):
    out = {}
    for rid in ids:
        r = json.loads((DATA / "regions" / f"{rid}.json").read_text())
        out[rid] = (r, shape(json.loads((DATA / r["location"]["boundary_file"]).read_text())["features"][0]["geometry"]))
    return out


def compute_members(mem, grid, dem, umask, vmask, vy_info, lat, wrb=None, props=None, old=None):
    """Per-member terrain/vineyard statistics, climate and (if rasters given) soil summary."""
    fwd = Transformer.from_crs(4326, grid["crs"], always_xy=True).transform

    def member_mask(g):
        return rasterize([(mapping(shp_transform(fwd, g)), 1)], out_shape=(grid["height"], grid["width"]),
                         transform=grid["transform"], fill=0, dtype=np.uint8).astype(bool)
    c_y = lat
    slope = B.terrain_stats(dem, umask, grid["res"])[1]
    aspect = B.aspect_arr(dem, grid["res"])
    union = unary_union([g for _, g in mem.values()])
    tcf = C.terraclimate_fetch(tuple(union.bounds), c_y)
    chf = None
    members = {}
    for rid, (r, g) in mem.items():
        m = member_mask(g)
        if m.sum() < 4:
            members[rid] = {"note": "Appellation smaller than four tile cells; statistics not computed at this resolution."}
            continue
        st = {"scope": "whole appellation area", **B._zstats(dem, slope, aspect, m)}
        vm = vmask & m
        if vm.sum() >= 20:
            st["vineyard"] = {"scope": f"OSM landuse=vineyard parcels inside the appellation ({grid['res']} m grid, all-touched)",
                              **B._zstats(dem, slope, aspect, vm), "cells": int(vm.sum())}
            band, kind = vm, "OSM vineyard parcels"
        else:
            why = ("OSM vineyard layer could not be fetched for this tile (to be refreshed)" if (vy_info or {}).get("error")
                   else f"too few OSM vineyard parcels in the appellation ({int(vm.sum())} cells)")
            st["vineyard"] = {"value": None, "note": why[0].upper() + why[1:] + "."}
            band, kind = m, "whole appellation area (no vineyard layer: includes non-vineyard land)"
        tc = C.terraclimate_weighted(tcf, band, grid)
        clim = {"dataset": "TerraClimate monthly 1991-2020 (1/24 deg, ~4 km)", "period": "1991-2020",
                **{k: tc[k] for k in ("gst_c", "gdd_winkler", "huglin", "rain_annual_mm", "rain_gs_mm", "koppen")},
                "interannual_sd": {k: tc[k + "_sd"] for k in ("gst_c", "gdd_winkler", "huglin", "rain_annual_mm", "rain_gs_mm")},
                "monthly_tmean_c": tc["monthly_tmean_c"], "monthly_precip_mm": tc["monthly_precip_mm"],
                "method": {"gdd": "Winkler, monthly method (slightly lower than daily-data GDD in shoulder months)",
                           "weighting": f"{kind} ({int(dem[band].min())}-{int(dem[band].max())} m)",
                           "growing_season": "Apr-Oct" if c_y >= 0 else "Oct-Apr"},
                "cells": tc["cells"], "sources": [C.src("terraclimate")],
                "review": {"status": "unvalidated", "notes": [] if vm.sum() >= 20 else
                           ["No vineyard layer: values average the whole appellation, including land that is not planted "
                            "(e.g. plains, towns, forest); read with caution."]}}
        relief = st["alt_p90_m"] - st["alt_p10_m"]
        if relief >= 400:
            try:
                if chf is None:
                    chf = C.chelsa_fetch(tuple(union.bounds), c_y)
                ch = C.chelsa_weighted(chf, band, grid)
                diffs, flags = C.compare(tc, ch)
                clim["cross_check"] = {"dataset": "CHELSA V2.1 1981-2010 (30 arc-s, ~1 km)",
                                       "reason": f"complex terrain: p10-p90 altitude range {relief} m >= 400 m",
                                       **{k: ch[k] for k in ("gst_c", "gdd_winkler", "huglin", "rain_annual_mm", "rain_gs_mm", "koppen")},
                                       "relative_diff_pct": diffs, "flags": flags, "sources": [C.src("chelsa")]}
                clim["review"] = {"status": "disagreement" if flags else "cross_checked_agree",
                                  "notes": clim["review"]["notes"] + flags}
            except Exception as e:  # cross-check is optional; record why it is missing
                clim["review"]["notes"].append(f"CHELSA cross-check failed: {type(e).__name__}")
        soil = B.soil_summary(wrb, props, m) if wrb is not None else ((old or {}).get(rid) or {}).get("soil_summary")
        members[rid] = {"climate": clim, "elevation_stats": st, "soil_summary": soil}

    return members, chf is not None


def refresh_vineyards(tid):
    """Re-fetch OSM vineyards for a baked tile and recompute member statistics and climate (soil kept)."""
    from rasterio.transform import from_origin
    d = WEB / tid
    meta = json.loads((d / "meta.json").read_text())
    x0, y0, x1, y1 = meta["bounds_utm"]
    W, H, res = meta["grid"]["width"], meta["grid"]["height"], meta["grid"]["res_m"]
    from pyproj import CRS
    grid = {"crs": CRS.from_string(meta["crs"]), "transform": from_origin(x0, y1, res, res), "width": W, "height": H, "res": res,
            "bounds_ll": tuple(meta["bounds"]), "bounds_utm": (x0, y0, x1, y1)}
    dem = TC.read_dem(d, meta)
    mem = member_geoms(list(meta["members"]))
    union = unary_union([g for _, g in mem.values()])
    fwd = Transformer.from_crs(4326, grid["crs"], always_xy=True).transform
    umask = rasterize([(mapping(shp_transform(fwd, union)), 1)], out_shape=(H, W), transform=grid["transform"], fill=0,
                      dtype=np.uint8).astype(bool)
    polys, vy_info = B.fetch_vineyards(tuple(union.bounds))
    if not polys:
        return False, (vy_info or {}).get("error", "no parcels")
    vmask = rasterize([(mapping(shp_transform(fwd, p)), 1) for p in polys if not p.is_empty], out_shape=(H, W),
                      transform=grid["transform"], fill=0, dtype=np.uint8, all_touched=True).astype(bool)
    TC.save_layer(d / "vineyards.png", (vmask & umask).astype(np.uint8) * 255)
    members, chf_used = compute_members(mem, grid, dem, umask, vmask, vy_info, union.representative_point().y,
                                        old=meta["members"])
    meta["members"], meta["vineyards"] = members, vy_info
    meta["files"]["vineyards"] = "vineyards.png"
    meta["sources"] = [s for s in meta["sources"] if "OpenStreetMap" not in s.get("title", "")] + [
        {"url": "https://www.openstreetmap.org/copyright", "title": f"OpenStreetMap landuse=vineyard via Overpass "
         f"({vy_info.get('endpoint')}), data as of {vy_info.get('osm_timestamp')}",
         "publisher": "© OpenStreetMap contributors (ODbL 1.0)", "accessed": TODAY, "tier": "secondary"}]
    meta["vineyards_refreshed_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    return True, vy_info.get("features")


def redo_imagery(tid, img_px):
    """Rebuild only the Sentinel-2 composite of a baked tile (grid restored from meta.json)."""
    from rasterio.transform import from_origin
    from pyproj import CRS
    d = WEB / tid
    meta = json.loads((d / "meta.json").read_text())
    x0, y0, x1, y1 = meta["bounds_utm"]
    W, H, res = meta["grid"]["width"], meta["grid"]["height"], meta["grid"]["res_m"]
    grid = {"crs": CRS.from_string(meta["crs"]), "transform": from_origin(x0, y1, res, res), "width": W, "height": H, "res": res,
            "bounds_ll": tuple(meta["bounds"]), "bounds_utm": (x0, y0, x1, y1)}
    lat = (meta["bounds"][1] + meta["bounds"][3]) / 2
    img, imeta = B.bake_imagery(grid, lat, img_px, per_tile_n=6)
    Image.fromarray(img).save(d / "image.webp", quality=74, method=6)
    meta["imagery"] = {"product": "Sentinel-2 L2A", **{k: imeta[k] for k in ("date_range", "n_used", "mgrs_tiles", "holes_pct")},
                       "composite": "per-pixel median of SCL-masked TCI scenes, common percentile stretch",
                       "rebuilt_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))


SKIP_VINEYARDS = False


def bake_tile(t, max_px, img_px):
    t0 = time.time()
    tid = t["id"]
    out = WEB / tid
    tmp = WEB / (tid + ".partial")
    tmp.mkdir(parents=True, exist_ok=True)  # claimed (created empty) by main(); any earlier content is a failed attempt
    for x in tmp.iterdir():
        shutil.rmtree(x) if x.is_dir() else x.unlink()
    mem = member_geoms(t["members"])
    union = unary_union([g for _, g in mem.values()])
    grid = B.make_grid(union, max_px)
    fwd = Transformer.from_crs(4326, grid["crs"], always_xy=True).transform
    def member_mask(g):  # computed on demand: tiles can hold hundreds of members (e.g. Burgundy climats)
        return rasterize([(mapping(shp_transform(fwd, g)), 1)], out_shape=(grid["height"], grid["width"]),
                         transform=grid["transform"], fill=0, dtype=np.uint8).astype(bool)
    umask = member_mask(union)

    dem, glo, used, missing, sea = B.bake_dem(grid)
    if missing and umask.any() and (dem[umask] == 0.0).mean() > 0.01:
        # A tile can be absent for two reasons. Copernicus publishes no tile that is all ocean: its own tile lists
        # (tileList.txt of the GLO-30 and GLO-90 buckets, fetched 12 Dec 2026) leave those out, and sea level there is
        # what the DEM itself gives the sea. Any other absent tile is land that failed to load, and sea level there
        # would be invented terrain, so the bake stops.
        listed = set()
        for g_ in (30, 90):
            lf = RAW / "bakecache" / f"copdem_{g_}_tileList.txt"
            if not lf.exists():
                try:
                    import requests
                    r = requests.get(f"https://copernicus-dem-{g_}m.s3.amazonaws.com/tileList.txt", timeout=60,
                                     headers={"User-Agent": "TerroirAtlas-pipeline/0.1 (open-data research)"})
                    r.raise_for_status()
                    lf.parent.mkdir(parents=True, exist_ok=True)
                    lf.write_text(r.text)
                except Exception:
                    pass  # no list: every absent square counts as land and the bake stops, as before
            listed |= set(lf.read_text().split()) if lf.exists() else set()
        land = [m for m in missing if not listed or m in listed or m.replace("_COG_10_", "_COG_30_") in listed]
        if land:
            raise RuntimeError(f"no DEM data over the appellation (absent tiles {land}); not baking a flat tile")
    base_dm = int(np.floor(dem.min() * 10))
    step = HEIGHT_STEP_DM  # 1 m steps: far below the DEM's own vertical accuracy (~2-4 m), much smaller files
    enc = np.clip(np.round((dem * 10 - base_dm) / step), 0, 65535).astype(np.uint16)
    henc = TC.write_height(tmp / "height.webp", enc)  # exact MED-predictor form (tile_codec.py)

    c = union.representative_point()
    img, imeta = B.bake_imagery(grid, c.y, img_px, per_tile_n=6)
    Image.fromarray(img).save(tmp / "image.webp", quality=74, method=6)

    wrb, props = B.soil_rasters(grid)
    TC.save_layer(tmp / "soil.png", B.soil_rgba(wrb))

    if SKIP_VINEYARDS:  # OSM layer left for a later --refresh-vineyards run (the error key marks it for that)
        polys, vy_info = None, {"error": "not fetched in this batch (Overpass unreachable from the build machine); refresh with --refresh-vineyards"}
    else:
        polys, vy_info = B.fetch_vineyards(tuple(union.bounds))
    vmask = np.zeros_like(umask)
    if polys:
        shapes = [(mapping(shp_transform(fwd, p)), 1) for p in polys if not p.is_empty]
        if shapes:
            vmask = rasterize(shapes, out_shape=umask.shape, transform=grid["transform"], fill=0, dtype=np.uint8,
                              all_touched=True).astype(bool)
        TC.save_layer(tmp / "vineyards.png", (vmask & umask).astype(np.uint8) * 255)
    elif polys is None:
        vy_info = {**(vy_info or {}), "error": (vy_info or {}).get("error", "Overpass unreachable")}

    members, chf_used = compute_members(mem, grid, dem, umask, vmask, vy_info, c.y, wrb=wrb, props=props)
    span = max(grid["width"], grid["height"]) * grid["res"]
    meta = {
        "tile": tid, "members": members, "bounds": [round(x, 6) for x in grid["bounds_ll"]], "crs": grid["crs"].to_string(),
        "bounds_utm": [round(x, 1) for x in grid["bounds_utm"]],
        "grid": {"width": grid["width"], "height": grid["height"], "res_m": grid["res"]},
        "exaggeration": B.choose_exaggeration(float(dem.max() - dem.min()), span), "base_dm": base_dm, "sea_level_dm": -base_dm,
        "z_range_m": [round(float(dem.min()), 1), round(float(dem.max()), 1)],
        **henc, "height_step_dm": step,
        "dem": {"product": f"Copernicus GLO-{glo}" + (" (GLO-90 where GLO-30 has no public tile)" if any("_COG_30_" in u for u in used) and glo == 30 else ""),
                "tiles": used, "absent_tiles_ocean": missing},
        "imagery": {"product": "Sentinel-2 L2A", **{k: imeta[k] for k in ("date_range", "n_used", "mgrs_tiles", "holes_pct")},
                    "composite": "per-pixel median of SCL-masked TCI scenes, common percentile stretch"},
        "soil": {"legend": B.soil_legend(wrb)},
        "vineyards": vy_info,
        "files": {"height": "height.webp", "image": "image.webp", "soil": "soil.png",
                  **({"vineyards": "vineyards.png"} if (tmp / "vineyards.png").exists() else {})},
        "baked_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "bake_seconds": round(time.time() - t0),
        "sources": [B.src(f"dem{glo}"), B.src("s2"), B.src("soil"), C.src("terraclimate"),
                    *([C.src("chelsa")] if chf_used else []),
                    *([{"url": "https://www.openstreetmap.org/copyright", "title": f"OpenStreetMap landuse=vineyard via Overpass "
                        f"({vy_info.get('endpoint')}), data as of {vy_info.get('osm_timestamp')}",
                        "publisher": "© OpenStreetMap contributors (ODbL 1.0)", "accessed": TODAY, "tier": "secondary"}]
                      if (vy_info or {}).get("endpoint") else [])],
    }
    (tmp / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    if out.exists():
        shutil.rmtree(out)
    tmp.rename(out)
    return meta


RUN_START = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=5)  # pool workers start within seconds of each other


def failed_since(t0):
    out = set()
    if LOG.exists():
        for line in LOG.read_text().splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if not r.get("ok") and dt.datetime.fromisoformat(r["at"]) >= t0:
                out.add(r["tile"])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-px", type=int, default=1536)
    ap.add_argument("--img-px", type=int, default=1536)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--skip-country", nargs="*", default=[])
    ap.add_argument("--skip-tile", nargs="*", default=[], help="leave these tile ids out (e.g. one too large to bake in one go)")
    ap.add_argument("--max-extent-km", type=float, default=None, help="skip tiles wider than this (bake those with fewer workers: they need several GB of memory each)")
    ap.add_argument("--min-extent-km", type=float, default=None, help="only tiles at least this wide")
    ap.add_argument("--country", nargs="*", default=[], help="bake only these countries")
    ap.add_argument("--skip-vineyards", action="store_true", help="bake without the OSM vineyard layer (marked for --refresh-vineyards)")
    ap.add_argument("--refresh-vineyards", action="store_true", help="re-fetch OSM for baked tiles that have no vineyard layer")
    ap.add_argument("--redo-imagery", nargs="*", help="rebuild the imagery of these baked tiles (or all batch tiles if none given)")
    ap.add_argument("--worker", default="1", help="label of this worker in the pool (logs only)")
    ap.add_argument("--max-site-mb", type=int, default=0,
                    help="stop claiming new tiles once the deployed site (as tools/deploy_pages.sh assembles it) would reach this size")
    ap.add_argument("--shard", default="0/1", help="i/n: bake only every n-th tile starting at i (parallel workers)")
    a = ap.parse_args()
    global SKIP_VINEYARDS
    SKIP_VINEYARDS = a.skip_vineyards
    if a.redo_imagery is not None:
        ids = a.redo_imagery or sorted(p.name for p in WEB.iterdir() if p.name.startswith("t-") and not p.name.endswith(".partial")
                                       and (p / "meta.json").exists() and "rebuilt_at" not in json.loads((p / "meta.json").read_text())["imagery"])
        for tid in ids:
            try:
                redo_imagery(tid, a.img_px)
                print("imagery rebuilt", tid, flush=True)
            except Exception as e:
                print("imagery FAILED", tid, type(e).__name__, e, flush=True)
        return
    if a.refresh_vineyards:
        for d in sorted(WEB.iterdir()):
            mf = d / "meta.json"
            if d.name.endswith(".partial") or not mf.exists():
                continue
            m = json.loads(mf.read_text())
            # --only: refresh the named tiles (e.g. after a member boundary changed); otherwise only failed fetches
            if "members" in m and ((a.only and d.name in a.only) or (not a.only and m.get("vineyards", {}).get("error"))):
                ok, info = refresh_vineyards(d.name)
                print("refresh", d.name, "ok" if ok else "FAILED", info, flush=True)
        return
    plan = json.loads((DATA / "tiles_plan.json").read_text())
    done = 0
    si, sn = (int(x) for x in a.shard.split("/"))
    for k, t in enumerate(plan):
        if k % sn != si:
            continue
        if a.only and t["id"] not in a.only:
            continue
        if t["id"] in a.skip_tile:
            continue
        if (a.max_extent_km and t["extent_km"] > a.max_extent_km) or (a.min_extent_km and t["extent_km"] < a.min_extent_km):
            continue
        if t["country"] in a.skip_country or (a.country and t["country"] not in a.country):
            continue
        if t.get("baked_trial") or (WEB / t["id"] / "meta.json").exists():
            continue
        if a.max_site_mb and site_mb() >= a.max_site_mb:
            print(f"site is {site_mb()} MB, at the --max-site-mb {a.max_site_mb} cap: stopping", flush=True)
            break
        # a tile that already failed during this pool run (another worker) is left for an explicit --only retry
        if t["id"] in failed_since(RUN_START):
            continue
        try:  # atomic claim: mkdir fails if another worker already holds this tile, so any number of workers can share the plan
            (WEB / (t["id"] + ".partial")).mkdir(parents=True)
        except FileExistsError:
            continue
        try:
            print(f"[{t['id']}] {len(t['members'])} members, {t['extent_km']} km", flush=True)
            for attempt in (1, 2):  # one retry for transient network errors (truncated COG reads, STAC/HTTP timeouts)
                try:
                    m = bake_tile(t, a.max_px, a.img_px)
                    break
                except Exception as e:
                    transient = type(e).__name__ in ("RasterioIOError", "APIError", "ConnectionError", "ReadTimeout",
                                                     "ChunkedEncodingError", "CPLE_HttpResponseError") or "Cannot read" in str(e)
                    if attempt == 2 or not transient:
                        raise
                    print(f"  transient {type(e).__name__}; retrying in 30 s", flush=True)
                    time.sleep(30)
            rec = {"tile": t["id"], "ok": True, "seconds": m["bake_seconds"], "members": len(t["members"])}
            print(f"  ok in {m['bake_seconds']} s", flush=True)
        except Exception as e:
            shutil.rmtree(WEB / (t["id"] + ".partial"), ignore_errors=True)  # allow a clean retry later
            rec = {"tile": t["id"], "ok": False, "error": f"{type(e).__name__}: {e}"[:400], "trace": traceback.format_exc()[-1500:]}
            print(f"  FAILED {rec['error']}", flush=True)
        rec["at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        with LOG.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        done += 1
        if a.limit and done >= a.limit:
            break


def site_mb():
    """Size in MB of what tools/deploy_pages.sh copies, plus 2 MB per tile being baked right now (in-flight work)."""
    import subprocess
    parts = ["index.html", "manifest.webmanifest", "sw.js", "app", "vendor", "icons", "data/web", "data/regions", "data/grapes",
             "data/boundaries", "data/countries.json"]
    out = subprocess.run(["du", "-smc", *[str(ROOT / p) for p in parts]], capture_output=True, text=True).stdout
    total = int(out.strip().splitlines()[-1].split()[0])
    return total + 2 * len(list(WEB.glob("*.partial")))


if __name__ == "__main__":
    main()
