"""Data checks for Terroir Atlas. Exit code 1 on any failure.

1. Schema: every JSON in data/ validates against its schema; every fact group has sources (enforced by schema).
2. Coverage: data/countries.json contains every in-scope country (rebuilt by build_countries.py; it fails the build
   itself if anything is missing) and no record anywhere has an excluded country (US, ES, AU or their territories).
3. Grape cross-links (region -> grape and grape -> region) once grapes/regions carry links.
4. Boundary containment: added in Phase 2 when boundaries are baked.
"""
import json
import pathlib
import sys

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schema"
DATA = ROOT / "data"
CFG = yaml.safe_load((ROOT / "pipeline" / "config" / "countries.yaml").read_text())
EXCLUDED = set(CFG["excluded"]) | set(CFG["excluded_territories"])

registry = Registry()
schemas = {}
for f in SCHEMA.glob("*.schema.json"):
    s = json.loads(f.read_text())
    schemas[f.name] = s
    registry = registry.with_resource(f.name, Resource.from_contents(s))
    registry = registry.with_resource(s["$id"], Resource.from_contents(s))


def validator(name):
    return Draft202012Validator(schemas[name], registry=registry)


def main():
    fails, report = [], []

    # 1. schema
    cv = validator("country.schema.json")
    countries = json.loads((DATA / "countries.json").read_text())
    n_err = 0
    for c in countries:
        for e in cv.iter_errors(c):
            n_err += 1
            fails.append(f"country {c.get('iso2')}: {e.message[:200]} at {list(e.path)}")
    report.append(f"[schema] countries: {len(countries)} records, {n_err} errors")

    rv = validator("region.schema.json")
    regions, n_err = [], 0
    for f in sorted((DATA / "regions").glob("*.json")):
        if f.name == "index.json":
            continue
        r = json.loads(f.read_text())
        regions.append(r)
        for e in rv.iter_errors(r):
            n_err += 1
            if n_err < 30:
                fails.append(f"region {f.name}: {e.message[:200]} at {list(e.path)}")
        if r["id"] + ".json" != f.name:
            fails.append(f"region {f.name}: id mismatch {r['id']}")
    report.append(f"[schema] regions: {len(regions)} records, {n_err} errors")

    gv = validator("grape.schema.json")
    grapes, n_err = [], 0
    gdir = DATA / "grapes"
    for f in sorted(gdir.glob("*.json")) if gdir.exists() else []:
        if f.name == "index.json":
            continue
        g = json.loads(f.read_text())
        grapes.append(g)
        for e in gv.iter_errors(g):
            n_err += 1
            if n_err < 30:
                fails.append(f"grape {f.name}: {e.message[:200]} at {list(e.path)}")
    report.append(f"[schema] grapes: {len(grapes)} records, {n_err} errors")

    tv = validator("tile-meta.schema.json")
    tiles, n_err = 0, 0
    for f in sorted((DATA / "tiles").glob("*/meta.json")) if (DATA / "tiles").exists() else []:
        tiles += 1
        m = json.loads(f.read_text())
        for e in tv.iter_errors(m):
            n_err += 1
            fails.append(f"tile {f.parent.name}: {e.message[:200]} at {list(e.path)}")
        for k, fn in m.get("files", {}).items():
            if not (f.parent / fn).exists():
                fails.append(f"tile {f.parent.name}: missing {fn}")
        if m.get("region") not in {r["id"] for r in regions}:
            fails.append(f"tile {f.parent.name}: unknown region")
    report.append(f"[schema] tiles: {tiles} meta.json, {n_err} errors")

    # 2. coverage / exclusions
    bad = [c["iso2"] for c in countries if c["iso2"] in EXCLUDED]
    bad += [r["id"] for r in regions if r["country"] in EXCLUDED or set(r["classification"].get("cross_border", [])) & EXCLUDED]
    if bad:
        fails.append(f"excluded-country records present: {bad}")
    cov = (ROOT / "pipeline" / "coverage_report.md").read_text()
    if "**Check: PASS**" not in cov:
        fails.append("coverage_report.md does not report PASS")
    ids = {c["iso2"] for c in countries}
    orphan = sorted({r["country"] for r in regions} - ids)
    if orphan:
        fails.append(f"regions reference countries not in countries.json: {orphan}")
    report.append(f"[coverage] excluded-country records: {len(bad)}; coverage report PASS: {'**Check: PASS**' in cov}; "
                  f"region countries missing from country list: {orphan}")

    # 3. grape cross-links
    gids = {g["id"] for g in grapes}
    rids = {r["id"] for r in regions}
    missing_g, missing_back = [], []
    for r in regions:
        for k in ("principal", "secondary"):
            for gid in r.get("grapes", {}).get(k, []):
                if gid not in gids:
                    missing_g.append((r["id"], gid))
    for g in grapes:
        for rid in g.get("regions", []):
            if rid not in rids:
                missing_back.append((g["id"], rid))
    if missing_g or missing_back:
        fails.append(f"grape cross-links broken: {missing_g[:10]} {missing_back[:10]}")
    linked = sum(1 for r in regions if r.get("grapes"))
    report.append(f"[crosslink] regions with grape lists: {linked} (filled in Phase 4); broken links: {len(missing_g) + len(missing_back)}")

    # 4. boundaries: every region inside its country, every child inside its parent.
    # Country polygons: Eurostat GISCO CNTR_RG_01M_2024 (official 1:1 million, incl. small islands), simplified ~200 m
    # and indexed (STRtree) to keep memory low.
    from shapely.geometry import shape
    from shapely.strtree import STRtree
    gisco = json.loads((ROOT / "pipeline" / "raw" / "gisco" / "CNTR_RG_01M_2024_4326.geojson").read_text())
    isos, raw, shrunk = [], [], []
    for ft in gisco["features"]:
        iso = {"EL": "GR", "UK": "GB"}.get(ft["properties"]["CNTR_ID"], ft["properties"]["CNTR_ID"])
        g = shape(ft["geometry"]).buffer(0).simplify(0.002, preserve_topology=True)
        isos.append(iso)
        raw.append(g)
        shrunk.append(g.buffer(-0.01))  # ~1 km: generalised borders vs municipal outlines do not count as overlap
    del gisco
    tree = STRtree(raw)
    have_iso = set(isos)
    bfile = {r["id"]: r.get("location", {}).get("boundary_file") for r in regions}

    def load(rid):
        # parcel-level outlines (INAO) can hold thousands of parts: simplify to ~50 m for these area tests
        g = shape(json.loads((DATA / bfile[rid]).read_text())["features"][0]["geometry"])
        g = g if g.is_valid else g.buffer(0)
        return g.simplify(0.0005, preserve_topology=True)

    def inside_fraction(child, pid):
        """Share of the child's area inside its parent, on a ~100 m raster grid (parent dilated by one cell ~100 m).
        Rasterising avoids buffering parcel-level outlines with thousands of parts, which exhausts memory."""
        from rasterio.features import rasterize
        from rasterio.transform import from_origin
        from scipy.ndimage import binary_dilation
        parent = load(pid)
        x0, y0, x1, y1 = child.bounds
        res = 0.001
        w, h = max(1, int((x1 - x0) / res) + 3), max(1, int((y1 - y0) / res) + 3)
        tr = from_origin(x0 - res, y1 + res, res, res)
        cm = rasterize([child], out_shape=(h, w), transform=tr, all_touched=False).astype(bool)
        if not cm.any():
            cm = rasterize([child], out_shape=(h, w), transform=tr, all_touched=True).astype(bool)
        pm = binary_dilation(rasterize([parent], out_shape=(h, w), transform=tr, all_touched=True).astype(bool))
        return float((cm & pm).sum() / max(cm.sum(), 1))

    checked, outside, notin_parent = 0, [], []
    for r in regions:
        bf = bfile[r["id"]]
        if not bf:
            continue
        g = load(r["id"])
        if not g.area:
            continue
        checked += 1
        if r["country"] not in have_iso:
            outside.append((r["id"], "no country polygon"))
            continue
        own = {r["country"], *r["classification"].get("cross_border", [])}
        near = tree.query(g.envelope.buffer(0.5, quad_segs=1))  # candidate countries within ~50 km
        other = sum(g.intersection(shrunk[i]).area for i in near if isos[i] not in own and not shrunk[i].is_empty
                    and shrunk[i].intersects(g))
        c = g.representative_point()
        dist = {}
        for i in near:
            dist[isos[i]] = min(dist.get(isos[i], 1e9), raw[i].distance(c))
        own_d = min((dist[o] for o in own if o in dist), default=1e9)
        nearest = min(dist, key=dist.get) if dist else None
        if other / g.area > 0.05 or (nearest and nearest not in own and dist[nearest] < own_d):
            outside.append((r["id"], round(other / g.area, 3), nearest))
        pid = r.get("parent")
        if pid and bfile.get(pid):
            frac = inside_fraction(g, pid)
            if frac < 0.90:
                notin_parent.append((r["id"], pid, round(frac, 3)))
    if outside or notin_parent:
        fails.append(f"boundary containment: outside country {outside[:20]}; outside parent {notin_parent[:20]}")
    report.append(f"[boundary] {checked} boundaries checked; overlapping another country (>5 %) or nearer another country: "
                  f"{len(outside)}; child outside parent (<90 %): {len(notin_parent)}")

    print("\n".join(report))
    if fails:
        print("\nFAILURES:")
        print("\n".join(fails[:60]))
        sys.exit(1)
    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
