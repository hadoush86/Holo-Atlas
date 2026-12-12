"""Apply boundary decisions from pipeline/config/boundary_overrides.json (run after build_boundaries.py).
Each entry copies the outline of another record (same dataset), recomputes centroid and bbox, sets the note and adds
the source that names the area, and drops any boundary_warning the old outline carried. Keeps trailing newlines."""
import json
import pathlib
import shutil

from shapely.geometry import shape
from shapely.ops import unary_union

ROOT = pathlib.Path(__file__).resolve().parents[2]
REG, BND = ROOT / "data/regions", ROOT / "data"
CFG = json.loads((ROOT / "pipeline/config/boundary_overrides.json").read_text())

for rid, o in CFG.items():
    if rid == "note":
        continue
    f = REG / f"{rid}.json"
    raw = f.read_text()
    r = json.loads(raw)
    src = json.loads((REG / f"{o['use_outline_of']}.json").read_text())["location"]
    loc = r["location"]
    old_file = BND / loc["boundary_file"]
    shutil.copyfile(BND / src["boundary_file"], old_file)
    fc = json.loads(old_file.read_text())
    for ft in fc["features"]:
        ft["properties"] = {**ft["properties"], "id": rid, "outline_of": o["use_outline_of"]}
    old_file.write_text(json.dumps(fc, separators=(",", ":")))
    g = unary_union([shape(ft["geometry"]) for ft in fc["features"]])
    c = g.representative_point()
    loc.update({"centroid": [round(c.x, 5), round(c.y, 5)], "bbox": [round(x, 5) for x in g.bounds],
                "boundary_note": o["boundary_note"], "boundary_decision": o["decided"]})
    loc["sources"] = [s for s in loc["sources"] if s.get("url") != o["source"]["url"]] + [o["source"]]
    loc.pop("boundary_warning", None)
    f.write_text(json.dumps(r, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else ""))
    print(rid, "outline from", o["use_outline_of"], "bbox", loc["bbox"])
