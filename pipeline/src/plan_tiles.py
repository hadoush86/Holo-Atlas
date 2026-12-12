"""Plan shared terrain tiles: nested and neighbouring appellations are baked together.

Every region with a boundary belongs to exactly one tile. Regions wider than MAX_KM get their own tile (coarser DEM).
Smaller regions are clustered greedily (nearest first) while the union stays within MAX_KM on its longer side.
A single-member tile keeps the region id as its tile id (continuity with the Phase 2 trial tiles).
Writes data/tiles_plan.json: [{id, members, bbox, extent_km, priority}].
"""
import json
import math
import pathlib

from shapely.geometry import shape

ROOT = pathlib.Path(__file__).resolve().parents[2]
REG = ROOT / "data" / "regions"
MAX_KM = 70.0
# Bake order: classic regions first (country priority), then the rest by country.
PRIORITY = ["FR", "IT", "DE", "PT", "NZ", "AT", "HU", "GR", "SI", "HR", "RO", "BG", "CZ", "SK", "CY", "MT", "LU", "BE",
            "NL", "DK", "GB", "BR", "CN", "UA", "PL"]


def km_extent(b):
    w, s, e, n = b
    lat = math.radians((s + n) / 2)
    return max((e - w) * 111.32 * math.cos(lat), (n - s) * 110.57)


def union_bbox(a, b):
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


# --add-uncovered: order of the new tiles (appellations before the broad PGI-type areas, then by country)
NEW_COUNTRY_ORDER = ["GE", "CH", "CL", "AR", "ZA", "IT", "FR", "PT", "DE", "AT", "HU", "MD", "BR", "GR", "SI", "RO", "CY",
                     "DK", "BG", "CZ", "BE", "GB", "SK", "MT", "NL"]
BROAD_LEVELS = {"PGI", "IGP (indicaţie geografică protejată)"}


def main(only_countries=None, add_uncovered=False):
    """only_countries: re-plan just these countries and keep every other tile (and its id) from the existing plan.
    add_uncovered: keep every existing tile (and its id) and plan new tiles only for regions no tile covers yet."""
    old_plan = json.loads((ROOT / "data" / "tiles_plan.json").read_text()) if add_uncovered else []
    covered = {m for t in old_plan for m in t["members"]}
    regs = []
    for f in sorted(REG.glob("*.json")):
        if f.name == "index.json":
            continue
        r = json.loads(f.read_text())
        loc = r.get("location") or {}
        if not loc.get("boundary_file"):
            continue
        if only_countries and r["country"] not in only_countries:
            continue
        if r["id"] in covered:
            continue
        g = shape(json.loads((ROOT / "data" / loc["boundary_file"]).read_text())["features"][0]["geometry"])
        regs.append({"id": r["id"], "country": r["country"], "bbox": g.bounds, "c": g.representative_point().coords[0],
                     "ext": km_extent(g.bounds),
                     "broad": (r.get("classification") or {}).get("level") in BROAD_LEVELS})
    tiles = []
    small = [r for r in regs if r["ext"] <= MAX_KM]
    for r in regs:
        if r["ext"] > MAX_KM:
            tiles.append({"id": r["id"], "members": [r["id"]], "bbox": r["bbox"], "extent_km": round(r["ext"], 1),
                          "country": r["country"]})
    left = {r["id"]: r for r in small}
    order = sorted(small, key=lambda r: (r["country"], r["c"][0]))
    n = 0
    for seed in order:
        if seed["id"] not in left:
            continue
        del left[seed["id"]]
        members, bb = [seed], seed["bbox"]
        while True:
            cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
            best = None
            for r in left.values():
                nb = union_bbox(bb, r["bbox"])
                if km_extent(nb) > MAX_KM:
                    continue
                d = (r["c"][0] - cx) ** 2 + (r["c"][1] - cy) ** 2
                if best is None or d < best[0]:
                    best = (d, r, nb)
            if not best:
                break
            _, r, bb = best
            members.append(r)
            del left[r["id"]]
        n += 1
        if only_countries or add_uncovered:
            tid = members[0]["id"] if len(members) == 1 else f"t-{sorted(m['id'] for m in members)[0]}"
        else:
            tid = members[0]["id"] if len(members) == 1 else f"t-{seed['country'].lower()}-{n:04d}"
        tiles.append({"id": tid, "members": sorted(m["id"] for m in members), "bbox": bb, "extent_km": round(km_extent(bb), 1),
                      "country": seed["country"]})
    # keep the Phase 2 trial tiles as they are
    trial = {"de-mosel", "pt-douro", "nz-central-otago"}
    for t in tiles:
        t["baked_trial"] = bool(set(t["members"]) & trial and t["id"] in trial)
        t["priority"] = PRIORITY.index(t["country"]) if t["country"] in PRIORITY else len(PRIORITY)
    if only_countries:
        old = json.loads((ROOT / "data" / "tiles_plan.json").read_text())
        tiles = [t for t in old if t["country"] not in only_countries] + tiles
    if add_uncovered:
        broad = {r["id"] for r in regs if r["broad"]}
        cr = {c: i for i, c in enumerate(NEW_COUNTRY_ORDER)}
        for t in tiles:  # appellation tiles first, then the broad areas; within each, by country, then larger clusters
            t["priority"] = 100 + (len(NEW_COUNTRY_ORDER) + 1 if all(m in broad for m in t["members"]) else 0) + cr.get(t["country"], len(NEW_COUNTRY_ORDER))
        tiles.sort(key=lambda t: (t["priority"], -len(t["members"]), t["id"]))
        print(f"kept {len(old_plan)} tiles, new {len(tiles)}")
        tiles = old_plan + tiles
    else:
        tiles.sort(key=lambda t: (t["priority"], -len(t["members"]), t["id"]))
    (ROOT / "data" / "tiles_plan.json").write_text(json.dumps(tiles, indent=0))
    sizes = [len(t["members"]) for t in tiles]
    print(f"regions with boundary: {len(regs)} -> tiles: {len(tiles)} (single {sizes.count(1)}, "
          f"max members {max(sizes)}, big >{MAX_KM} km: {sum(1 for r in regs if r['ext'] > MAX_KM)})")


if __name__ == "__main__":
    import sys
    main(set(sys.argv[sys.argv.index("--countries") + 1].split(",")) if "--countries" in sys.argv else None,
         add_uncovered="--add-uncovered" in sys.argv)
