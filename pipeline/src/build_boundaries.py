"""Download/convert region boundaries and attach them to region records.

Order of preference (project rule):
 1. Official register geodata  - New Zealand: IPONZ GI boundary shapefiles (one per GI).
 2. Peer-reviewed reconstruction of the official delimitation - EU wine PDOs: Candiago et al. (2022),
    Scientific Data 9:394, doi:10.1038/s41597-022-01513-0, figshare doi:10.6084/m9.figshare.19312094 (CC0).
    Built from the municipality lists in the eAmbrosia product specifications (snapshot 2021-11-04),
    so resolution = municipality. Flagged as such; legal delimitation may be parcel-level.
 3. OSM/Wikidata, 4. hand-drawn approx (flagged) - not used yet.
Writes data/boundaries/<iso>/<region-id>.geojson (EPSG:4326, simplified ~30 m) and updates data/regions/*.json.
Also derives NZ parent/child links by spatial containment (>= 90 % of child area inside parent).
"""
import json
import pathlib
import time
import zipfile

import fiona
import shapely
import requests
from pyproj import Transformer
from shapely.geometry import mapping, shape
from shapely.validation import make_valid
from shapely.ops import transform, unary_union  # noqa: shapely 2 deprecation is harmless here
import warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline" / "raw"
DATA = ROOT / "data"
REG = DATA / "regions"
BND = DATA / "boundaries"
UA = {"User-Agent": "Mozilla/5.0 TerroirAtlas-pipeline/0.1 (open-data research)"}
TODAY = time.strftime("%Y-%m-%d")
SIMPLIFY_DEG = 0.0003  # ~30 m

CANDIAGO_SRC = {"url": "https://doi.org/10.6084/m9.figshare.19312094.v1",
                "title": "Wine PDO map (EU_PDO.gpkg), Candiago et al. 2022, Sci Data 9:394, doi:10.1038/s41597-022-01513-0",
                "publisher": "Candiago S., Tscholl S., Bassani L., Fraga H., Egarter Vigl L. (Eurac Research) - figshare, CC0",
                "accessed": TODAY, "tier": "scholarly",
                "note": "Reconstructed from municipality lists in eAmbrosia specifications; snapshot 2021-11-04"}


def write_geojson(path, geom, props):
    path.parent.mkdir(parents=True, exist_ok=True)
    g = geom.simplify(SIMPLIFY_DEG, preserve_topology=True)
    g = shapely.set_precision(g, 1e-5)  # ~1 m grid, keeps the geometry valid
    if not g.is_valid:
        g = make_valid(g)
    if g.geom_type == "GeometryCollection":
        g = unary_union([x for x in g.geoms if x.geom_type in ("Polygon", "MultiPolygon")])
    fc = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": props, "geometry": mapping(g)}]}
    path.write_text(json.dumps(fc, separators=(",", ":")))
    return g


def location_block(geom, rel, tier, resolution, src, note=None):
    c = geom.representative_point()
    b = geom.bounds
    loc = {"boundary_file": rel, "boundary_source_tier": tier, "approx": tier == "approx", "resolution": resolution,
           "centroid": [round(c.x, 5), round(c.y, 5)], "bbox": [round(x, 5) for x in b], "sources": [src]}
    if note:
        loc["boundary_note"] = note
    return loc


def load_regions():
    regs = {}
    for f in REG.glob("*.json"):
        if f.name != "index.json":
            regs[f.stem] = json.loads(f.read_text())
    return regs


def eu(regs):
    by_reg = {}
    for rid, r in regs.items():
        c = r["classification"]
        for k in [c.get("register_id")] + c.get("other_register_ids", []):
            if k:
                by_reg[k] = rid
    tf = Transformer.from_crs("EPSG:3035", "EPSG:4326", always_xy=True).transform
    hit = miss = 0
    with fiona.open(RAW / "eu_pdo" / "EU_PDO.gpkg") as src:
        for f in src:
            pid = f["properties"]["PDOid"]
            rid = by_reg.get(pid)
            swapped = False
            if not rid:  # same dossier number, GI type changed since the 2021 snapshot (e.g. Balaton PDO -> PGI)
                alt = ("PGI" if pid.startswith("PDO") else "PDO") + pid[3:]
                rid = by_reg.get(alt)
                swapped = bool(rid)
            if not rid:
                miss += 1
                continue
            geom = transform(tf, shape(f["geometry"]))
            if not geom.is_valid:
                geom = geom.buffer(0)
            r = regs[rid]
            rel = f"boundaries/{r['country'].lower()}/{rid}.geojson"
            g = write_geojson(DATA / rel, geom, {"id": rid, "register_id": pid, "source": "Candiago et al. 2022 (CC0)"})
            note = ("Union of the municipalities listed in the product specification (2021 snapshot); "
                    "where the legal delimitation is parcel-level this outline is larger than the legal area.")
            if swapped:
                note += f" Dataset lists this area as {pid}; the current register entry is {r['classification']['register_id']}."
            r["location"] = location_block(g, rel, "scholarly_municipal", "municipality", CANDIAGO_SRC, note)
            hit += 1
    print(f"EU: {hit} boundaries attached, {miss} PDO features without a region record (excluded country or cancelled)")


def nz(regs):
    links = json.loads((RAW / "nz_gi_boundary_links.json").read_text())["gis"]
    tf = Transformer.from_crs("EPSG:4167", "EPSG:4326", always_xy=True).transform
    geoms = {}
    for ip, v in links.items():
        if not v.get("zip"):
            continue
        rid = next((k for k, r in regs.items() if r["classification"].get("register_id") == f"IPONZ IP {ip}"), None)
        if not rid:
            print("NZ: no region for", ip, v["name"])
            continue
        zpath = RAW / "nz_gi" / f"{ip}.zip"
        if not zpath.exists():
            rr = requests.get(v["zip"][0], headers=UA, timeout=180)
            rr.raise_for_status()
            zpath.write_bytes(rr.content)
            time.sleep(1)
        with zipfile.ZipFile(zpath) as z:
            shp = [n for n in z.namelist() if n.lower().endswith(".shp")][0]
            d = RAW / "nz_gi" / ip
            z.extractall(d)
        with fiona.open(d / shp) as c:
            crs = c.crs.to_epsg() if c.crs else 4167
            t = tf if crs in (4167, None) else Transformer.from_crs(f"EPSG:{crs}", "EPSG:4326", always_xy=True).transform
            geom = unary_union([transform(t, shape(f["geometry"])) for f in c])
        if not geom.is_valid:
            geom = geom.buffer(0)
        src = {"url": v["zip"][0], "title": f"IPONZ GI boundary data, {v['name']} (IP {ip})",
               "publisher": "Intellectual Property Office of New Zealand (IPONZ)", "accessed": TODAY, "tier": "official"}
        rel = f"boundaries/nz/{rid}.geojson"
        g = write_geojson(DATA / rel, geom, {"id": rid, "register_id": f"IPONZ IP {ip}", "source": "IPONZ"})
        regs[rid]["location"] = location_block(g, rel, "official", "register_polygon", src)
        geoms[rid] = geom
    # hierarchy by containment: parent = smallest GI containing >= 90 % of the child's area
    for cid, cg in geoms.items():
        best = None
        for pid, pg in geoms.items():
            if pid == cid or pg.area <= cg.area:
                continue
            if cg.intersection(pg).area / cg.area >= 0.90 and (best is None or pg.area < geoms[best].area):
                best = pid
        if best:
            regs[cid]["parent"] = best
            if cid not in regs[best]["children"]:
                regs[best]["children"].append(cid)
    for rid in geoms:
        regs[rid]["children"].sort()
        if regs[rid]["parent"]:
            regs[rid]["classification"]["status_note"] = (
                f"Parent derived by spatial containment of the official IPONZ boundaries (>= 90 % of area within {regs[rid]['parent']}).")
    print("NZ:", len(geoms), "boundaries;", {k: v["children"] for k, v in regs.items() if v["country"] == "NZ" and v["children"]})


def main():
    regs = load_regions()
    eu(regs)
    nz(regs)
    for rid, r in regs.items():
        if "location" in r:
            r["completeness"]["missing"] = [m for m in r["completeness"]["missing"] if m != "boundary"]
            if r["country"] == "NZ":
                r["completeness"]["missing"] = [m for m in r["completeness"]["missing"] if not m.startswith("hierarchy")]
        (REG / f"{rid}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    import cl_boundaries  # Chile: Decreto 464 legal limits as unions of BCN comunas/provinces (writes the cl-* records itself)
    cl_boundaries.main()
    import ar_boundaries  # Argentina: IGN departments/provinces and BAHRA points for the INV I.G.s (flagged approx)
    ar_boundaries.main()
    import ch_boundaries  # Switzerland: swisstopo cantons/municipalities (flagged approx)
    ch_boundaries.main()
    n = sum(1 for f in REG.glob("*.json") if f.name != "index.json" and "location" in json.loads(f.read_text()))
    print(f"regions with location: {n}/{len(regs)}")


if __name__ == "__main__":
    main()
