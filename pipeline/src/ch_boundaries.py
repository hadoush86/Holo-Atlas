"""Switzerland: locations for the ch-* records from swisstopo swissBOUNDARIES3D (release 2026-01, layers tlm_kantonsgebiet
and tlm_hoheitsgebiet; https://data.geo.admin.ch/ch.swisstopo.swissboundaries3d/), saved, not committed, in
pipeline/raw/ch_swisstopo/.

 - Cantonal AOCs (the AOC carrying the canton's name, and Rosso/Bianco/Rosato del Ticino): the canton polygon, flagged approx,
   because the AOC covers only the canton's registered vineyard land (cantonal vineyard register), not the whole canton.
 - Names that equal a current municipality (e.g. some Neuchâtel designations, Cheyres): that municipality's polygon,
   flagged approx (the designation's legal extent was not checked against the cantonal register).
 - Every other regional/local AOC and UK-protected name: no outline; framed by its canton(s), flagged approx.
"""
import json, pathlib, re, sys

import fiona
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform, unary_union
from unidecode import unidecode

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_boundaries import write_geojson, location_block  # noqa: E402
import ch_blw  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
GPKG = next((ROOT / "pipeline" / "raw" / "ch_swisstopo").glob("*.gpkg"), None)
DATA = ROOT / "data"
SRC = {"url": "https://data.geo.admin.ch/ch.swisstopo.swissboundaries3d/swissboundaries3d_2026-01/",
       "title": "swissBOUNDARIES3D, release 2026-01 (cantons, municipalities)", "publisher": "Federal Office of Topography swisstopo",
       "accessed": ch_blw.ACCESSED, "tier": "official"}
BFS = {"ZH": 1, "BE": 2, "LU": 3, "UR": 4, "SZ": 5, "OW": 6, "NW": 7, "GL": 8, "ZG": 9, "FR": 10, "SO": 11, "BS": 12, "BL": 13,
       "SH": 14, "AR": 15, "AI": 16, "SG": 17, "GR": 18, "AG": 19, "TG": 20, "TI": 21, "VD": 22, "VS": 23, "NE": 24, "GE": 25, "JU": 26}


def k(s):
    return re.sub(r"[^a-z0-9]+", " ", unidecode(s).lower()).strip()


def load():
    tf = Transformer.from_crs("EPSG:2056", "EPSG:4326", always_xy=True).transform
    cant, muni = {}, {}
    with fiona.open(GPKG, layer="tlm_kantonsgebiet") as c:
        for f in c:
            g = transform(lambda x, y, z=None: tf(x, y), shape(f["geometry"]))
            n = f["properties"]["kantonsnummer"]
            cant[n] = unary_union([cant[n], g]) if n in cant else g
    with fiona.open(GPKG, layer="tlm_hoheitsgebiet") as c:
        for f in c:
            p = f["properties"]
            if p.get("icc") != "CH" or p.get("objektart") != "Gemeindegebiet":
                continue
            g = transform(lambda x, y, z=None: tf(x, y), shape(f["geometry"]))
            key = (p["kantonsnummer"], k(p["name"]))
            muni[key] = unary_union([muni[key], g]) if key in muni else g
    return cant, muni


def cantons_of(r):
    rid = r["classification"]["register_id"]
    m = re.match(r"OFAG/BLW AOC (.+)$", rid)
    if m:
        return m.group(1).split("+")
    name = " / ".join([r["name"]["local"], *r["name"].get("alt", [])])
    return [ch_blw.UK_EXTRA[next(n for n in ch_blw.UK_EXTRA if k(n) == k(name))][0]]


def main():
    cant, muni = load()
    counts = {"canton": 0, "municipality": 0, "frame": 0}
    for f in sorted((DATA / "regions").glob("ch-*.json")):
        r = json.loads(f.read_text())
        cts = cantons_of(r)
        name = r["name"]["local"]
        lvl = r["classification"]["level"]
        geom, note, frame = None, None, None
        if lvl == ch_blw.LEVELS[0]:
            geom = cant[BFS[cts[0]]]
            note = (f"Drawn as the canton of {ch_blw.CANTON[cts[0]]}: the cantonal AOC covers the canton's registered vineyard land, "
                    "which is much smaller than this outline.")
        elif lvl != ch_blw.LEVELS[1] and len(cts) == 1 and (BFS[cts[0]], k(name)) in muni:  # regional AOCs span several communes
            geom = muni[(BFS[cts[0]], k(name))]
            note = (f"Drawn as the municipality of {name} ({ch_blw.CANTON[cts[0]]}); the designation's legal extent in the cantonal "
                    "register was not checked and covers only vineyard land.")
        else:
            frame = unary_union([cant[BFS[c]] for c in cts])
        if geom is not None:
            rel = f"boundaries/ch/{r['id']}.geojson"
            g = write_geojson(DATA / rel, geom, {"id": r["id"], "register_id": r["classification"]["register_id"], "source": "swisstopo"})
            r["location"] = location_block(g, rel, "approx", "approx", SRC, note)
            counts["canton" if lvl == ch_blw.LEVELS[0] else "municipality"] += 1
        else:
            p, b = frame.representative_point(), frame.bounds
            r["location"] = {"boundary_file": None, "boundary_source_tier": "approx", "approx": True, "resolution": "approx",
                             "centroid": [round(p.x, 5), round(p.y, 5)], "bbox": [round(x, 5) for x in b], "sources": [SRC],
                             "boundary_note": f"No outline; framed by the canton{'s' if len(cts) > 1 else ''} of "
                                              f"{' and '.join(ch_blw.CANTON[c] for c in cts)}."}
            counts["frame"] += 1
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print("CH:", counts)


if __name__ == "__main__":
    main()
