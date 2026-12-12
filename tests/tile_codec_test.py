"""Exactness of the terrain tile encodings (pipeline/src/tile_codec.py) and of the browser decoder (app/util.js).
Run: .venv/bin/python tests/tile_codec_test.py"""
import json, pathlib, subprocess, sys, tempfile
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline" / "src"))
import tile_codec as T  # noqa: E402

rng = np.random.default_rng(7)
cases = [rng.integers(0, 30000, s) for s in [(1, 1), (1, 9), (9, 1), (6, 5)]]
terrain = np.cumsum(np.cumsum(rng.integers(-4, 5, (257, 311)), 0), 1); terrain -= terrain.min()
cases += [terrain, np.zeros((4, 4), np.int64)]
for h in cases:
    assert np.array_equal(T.med_decode(T.med_encode(h)), h), h.shape

try:
    T.med_encode(np.array([[0, 65535]])); raise SystemExit("FAIL: out-of-range residual not refused")
except ValueError:
    pass

with tempfile.TemporaryDirectory() as td:
    huge = np.array([[0, 65535], [65535, 0]])
    assert "height_predictor" not in T.write_height(pathlib.Path(td) / "x.webp", huge)  # falls back to the plain form
    td = pathlib.Path(td)
    meta = {"base_dm": -37, "height_step_dm": 10, "grid": {"width": 311, "height": 257}}
    meta.update(T.write_height(td / "h.webp", terrain))
    assert np.array_equal(T.read_codes(td / "h.webp", meta), terrain)
    np.asarray(Image.open(td / "h.webp").convert("RGBA")).tofile(td / "px.bin")
    ((terrain * 10 - 37) / 10).astype("<f4").tofile(td / "ref.bin")
    (td / "meta.json").write_text(json.dumps(meta))
    js = f"""import {{ readFileSync }} from 'node:fs';
const {{ decodeHeights }} = await import({json.dumps((ROOT / 'app' / 'util.js').as_uri())});
const m = JSON.parse(readFileSync('{td}/meta.json')), px = new Uint8Array(readFileSync('{td}/px.bin'));
const ref = new Float32Array(readFileSync('{td}/ref.bin').buffer.slice(0)), h = decodeHeights(px, m.grid.width, m.grid.height, m);
let bad = 0; for (let i = 0; i < h.length; i++) if (h[i] !== ref[i]) bad++;
if (bad) {{ console.error('FAIL browser decoder', bad); process.exit(1); }}"""
    (td / "t.mjs").write_text(js)
    subprocess.run(["node", str(td / "t.mjs")], check=True)

    soil = np.zeros((40, 50, 4), np.uint8); soil[5:30, 5:40] = (120, 80, 40, 255); soil[10:20, 30:45] = (0, 90, 200, 255)
    T.save_layer(td / "s.png", soil)
    assert np.array_equal(np.asarray(Image.open(td / "s.png").convert("RGBA")), soil)
print("ok tile codec")
