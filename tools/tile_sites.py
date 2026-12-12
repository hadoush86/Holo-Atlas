"""Split the terrain tiles between the two GitHub Pages sites and write data/web/tile_sites.json for the app.

Main site (hadoush86/Terroir-Atlas, gh-pages): the tiles listed in pipeline/config/main_site_tiles.json (the 559 tiles
built up to 12 Dec 2026, about 580 MB) plus the app and data.
Second site (hadoush86/Terroir-Atlas-Tiles, gh-pages): every other baked tile, at the same full quality. GitHub Pages
limits each site to 1 GB, which is why the tiles are split (Hadoush's decision, 12 Dec 2026).

Both sites are on hadoush86.github.io, so the app fetches the second site's tiles from the same origin: no CORS
setup, and the service worker caches them like local tiles. app/util.js tileBase() reads the list.

Usage: python3 tools/tile_sites.py            (writes data/web/tile_sites.json, prints the split)
       python3 tools/tile_sites.py --remote   (prints the second site's tile ids, one per line, for deploy_tiles.sh)
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TILES = ROOT / "data/web/tiles"
REMOTE_BASE = "https://hadoush86.github.io/Terroir-Atlas-Tiles/tiles/"


def split():
    main = set(json.loads((ROOT / "pipeline/config/main_site_tiles.json").read_text())["tiles"])
    baked = sorted(d.name for d in TILES.iterdir() if d.is_dir() and not d.name.endswith(".partial") and (d / "meta.json").exists())
    return [t for t in baked if t in main], [t for t in baked if t not in main]


if __name__ == "__main__":
    main, remote = split()
    if "--remote" in sys.argv:
        if remote:
            print("\n".join(remote))
        sys.exit(0)
    (ROOT / "data/web/tile_sites.json").write_text(json.dumps({"remote_base": REMOTE_BASE, "remote": remote}, separators=(",", ":")))
    print(f"main site: {len(main)} tiles; second site: {len(remote)} tiles")
