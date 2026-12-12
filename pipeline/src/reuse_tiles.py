"""Show regions on terrain tiles that are already built, instead of baking new tiles for them.

A waiting region (in data/tiles_plan.json, tile not baked yet) is added as a member of a built tile when
  - its whole boundary lies inside the built tile, at least 1 km from the tile's edge, and
  - the built tile's grid is at least as fine as the grid its planned tile would get (no loss of resolution).
Its terrain, soil and climate statistics are computed on the built tile's grid from the same sources a bake uses
(DEM from the tile's own heights, SoilGrids, TerraClimate, CHELSA in complex terrain). The tile's OSM vineyard layer
was drawn for its first members only, so added members get no vineyard statistics until --refresh-vineyards.
The region is then taken out of its planned tile; a planned tile left with no members is dropped from the plan.

Usage: .venv/bin/python pipeline/src/reuse_tiles.py [--dry-run] [--only HOST_TILE ...]
"""
import argparse
import datetime as dt
import json
import pathlib
import sys

import numpy as np
from PIL import Image
from pyproj import CRS, Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from shapely.geometry import box, mapping
from shapely.ops import transform as shp_transform, unary_union
from shapely.validation import make_valid

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bake as B  # noqa: E402
import bake_tiles as BT  # noqa: E402
import tile_codec as TC  # noqa: E402

DATA, WEB = BT.DATA, BT.WEB
EDGE_M = 1000.0
VY_NOTE = ("not drawn for this appellation: it was added to an existing shared tile after the tile's OSM vineyard layer "
           "was made; refresh with --refresh-vineyards --only {tile}")


def built_tiles():
    out = {}
    for d in sorted(WEB.iterdir()):
        mf = d / "meta.json"
        if d.is_dir() and not d.name.endswith(".partial") and mf.exists():
            m = json.loads(mf.read_text())
            if "bounds_utm" in m and "crs" in m:
                out[d.name] = m
    return out


def plan_assignments(plan, built):
    """{host tile: [region ids]} and the updated plan."""
    hosts = {tid: (CRS.from_string(m["crs"]), box(*m["bounds_utm"]).buffer(-EDGE_M), m["grid"]["res_m"],
                   box(*m["bounds"]).buffer(0.05)) for tid, m in built.items()}
    fwd_cache = {}
    assign, new_plan = {}, []
    for t in plan:
        if t.get("baked_trial") or t["id"] in built or (WEB / (t["id"] + ".partial")).exists():
            new_plan.append(t)
            continue
        mem = {k: (r, make_valid(g)) for k, (r, g) in BT.member_geoms(t["members"]).items()}
        planned_res = B.make_grid(unary_union([g for _, g in mem.values()]), 1536)["res"]
        keep = []
        for rid, (_, g) in mem.items():
            best = None
            for tid, (crs, inner, res, llbox) in hosts.items():
                if res > planned_res or not llbox.contains(g):
                    continue
                fwd = fwd_cache.setdefault(crs.to_string(), Transformer.from_crs(4326, crs, always_xy=True).transform)
                if inner.contains(shp_transform(fwd, g)) and (best is None or res < best[1]):
                    best = (tid, res)
            if best:
                assign.setdefault(best[0], []).append(rid)
            else:
                keep.append(rid)
        if keep:
            new_plan.append({**t, "members": keep, **({"reused_out": sorted(set(t["members"]) - set(keep))}
                                                      if len(keep) < len(t["members"]) else {})})
        else:
            print(f"plan tile {t['id']} dropped: all {len(t['members'])} members shown on built tiles", flush=True)
    return assign, new_plan


def add_members(tid, ids):
    d = WEB / tid
    meta = json.loads((d / "meta.json").read_text())
    ids = [r for r in ids if r not in meta["members"]]
    if not ids:
        return 0
    x0, y0, x1, y1 = meta["bounds_utm"]
    W, H, res = meta["grid"]["width"], meta["grid"]["height"], meta["grid"]["res_m"]
    grid = {"crs": CRS.from_string(meta["crs"]), "transform": from_origin(x0, y1, res, res), "width": W, "height": H,
            "res": res, "bounds_ll": tuple(meta["bounds"]), "bounds_utm": (x0, y0, x1, y1)}
    dem = TC.read_dem(d, meta)
    mem = BT.member_geoms(ids)
    union = unary_union([make_valid(g) for _, g in mem.values()])

    fwd = Transformer.from_crs(4326, grid["crs"], always_xy=True).transform
    umask = rasterize([(mapping(shp_transform(fwd, union)), 1)], out_shape=(H, W), transform=grid["transform"], fill=0,
                      dtype=np.uint8).astype(bool)
    wrb, props = B.soil_rasters(grid)
    vy_info = {"error": VY_NOTE.format(tile=tid)}
    members, chf_used = BT.compute_members(mem, grid, dem, umask, np.zeros_like(umask), vy_info,
                                           union.representative_point().y, wrb=wrb, props=props)
    meta = json.loads((d / "meta.json").read_text())  # re-read: keep any change made meanwhile
    meta["members"].update(members)
    meta.setdefault("added_members", {}).update(
        {r: {"added_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "vineyard_layer": "not drawn"}
         for r in members})
    present = {x["class"] for x in meta["soil"]["legend"]}
    meta["soil"]["legend"] += [x for x in B.soil_legend(wrb) if x["class"] not in present]
    if chf_used and not any("CHELSA" in s.get("title", "") for s in meta["sources"]):
        meta["sources"].append(BT.C.src("chelsa"))
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    return len(members)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="list what would move, change nothing")
    ap.add_argument("--plan", action="store_true", help="write the shortened plan and the assignments, add nothing yet")
    ap.add_argument("--add", action="store_true", help="add the assigned regions to their built tiles")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    af = DATA.parent / "pipeline" / "raw" / "reuse_assign.json"
    if a.add:
        assign = json.loads(af.read_text())
        for tid, ids in sorted(assign.items()):
            if a.only and tid not in a.only:
                continue
            try:
                print(f"{tid}: +{add_members(tid, ids)} members", flush=True)
            except Exception as e:  # these regions are out of the plan: put them back with --restore
                print(f"{tid}: FAILED {type(e).__name__}: {e}", flush=True)
        return
    plan = json.loads((DATA / "tiles_plan.json").read_text())
    built = built_tiles()
    assign, new_plan = plan_assignments(plan, built)
    n = sum(len(v) for v in assign.values())
    print(f"{n} waiting regions fit {len(assign)} built tiles; plan {len(plan)} -> {len(new_plan)} tiles", flush=True)
    for tid, ids in sorted(assign.items()):
        print(f"  {tid} ({built[tid]['grid']['res_m']} m): {', '.join(ids)}")
    if a.plan:
        af.write_text(json.dumps(assign, indent=1) + "\n")
        (DATA / "tiles_plan.json").write_text(json.dumps(new_plan, indent=0))
        print("plan written; now run --add")


if __name__ == "__main__":
    main()
