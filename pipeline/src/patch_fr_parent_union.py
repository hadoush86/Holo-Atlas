"""One-off patch matching the build_fr_boundaries.py fix: add the parcels of complementary geographical names (DGC)
to their parent AOC outline, for the given parents only (a full INAO rebuild is not needed).
Usage: patch_fr_parent_union.py fr-givry fr-saumur ..."""
import json
import sys
import pathlib
from shapely.geometry import shape
from shapely.ops import unary_union

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_fr_boundaries import write, location, DATA, REG  # noqa: E402

NOTE = ("Official INAO parcel-level delimitation (areas where the AOC may be produced), dissolved from the published "
        "parcels, including the parcels of its complementary geographical names.")

for rid in sys.argv[1:]:
    r = json.loads((REG / f"{rid}.json").read_text())
    rel = r["location"]["boundary_file"]
    fc = json.loads((DATA / rel).read_text())
    gs = [shape(fc["features"][0]["geometry"]).buffer(0)]
    for c in r.get("children", []):
        cr = json.loads((REG / f"{c}.json").read_text())
        if cr["classification"]["level"].startswith("Dénomination géographique complémentaire"):
            gs.append(shape(json.loads((DATA / cr["location"]["boundary_file"]).read_text())["features"][0]["geometry"]).buffer(0))
    before = gs[0].area
    g = write(DATA / rel, unary_union(gs).buffer(0), fc["features"][0]["properties"])
    src_note = r["location"].get("boundary_note")
    r["location"] = location(g, rel, NOTE)
    (REG / f"{rid}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print(rid, f"area +{(g.area / before - 1) * 100:.1f} %", "(was:", src_note[:40], ")")
