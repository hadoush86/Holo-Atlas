"""Re-encode baked web tiles in place to the exact smaller forms in tile_codec.py (idempotent; skips .partial).

Usage: .venv/bin/python pipeline/src/repack_tiles.py [TILE_ID ...] [--jobs N]
"""
import argparse
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import tile_codec  # noqa: E402

WEB = pathlib.Path(__file__).resolve().parents[2] / "data" / "web" / "tiles"


def one(d):
    try:
        b, a = tile_codec.repack_tile(d)
        return d.name, b, a, None
    except Exception as e:  # leave the tile as it was
        return d.name, 0, 0, f"{type(e).__name__}: {e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tiles", nargs="*")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    dirs = [WEB / t for t in a.tiles] if a.tiles else sorted(
        d for d in WEB.iterdir() if d.is_dir() and not d.name.endswith(".partial") and (d / "meta.json").exists())
    tb = ta = 0
    with ProcessPoolExecutor(a.jobs) as ex:
        for name, b, af, err in ex.map(one, dirs, chunksize=4):
            tb += b; ta += af
            if err:
                print("FAILED", name, err, flush=True)
            elif b:
                print(f"{name}: {b // 1000} -> {af // 1000} kB", flush=True)
    print(f"total {tb / 1e6:.1f} -> {ta / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
