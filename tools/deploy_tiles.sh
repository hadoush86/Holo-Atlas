#!/usr/bin/env bash
# Deploy the terrain tiles that live on the second GitHub Pages site (hadoush86/Terroir-Atlas-Tiles), force-pushed to its
# orphan gh-pages branch like tools/deploy_pages.sh does for the main site. Which tiles go there: tools/tile_sites.py.
# Run tools/deploy_tiles.sh BEFORE tools/deploy_pages.sh, so the app never lists a tile that is not online yet.
# One-time setup by the account owner: the repository must be public, with Settings -> Pages -> Source = gh-pages (root).
# Usage: tools/deploy_tiles.sh [--dry-run]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${TMPDIR:-/tmp}/terroir-atlas-tiles-site"
REMOTE="${TILES_REMOTE:-https://github.com/hadoush86/Terroir-Atlas-Tiles}"
rm -rf "$OUT" && mkdir -p "$OUT/tiles"
cd "$ROOT"
python3 tools/tile_sites.py
python3 tools/tile_sites.py --remote | while read -r t; do [ -n "$t" ] || continue; cp -r "data/web/tiles/$t" "$OUT/tiles/"; done
N=$(ls "$OUT/tiles" | wc -l)
cat > "$OUT/index.html" <<EOF
<!doctype html><meta charset="utf-8"><title>Terroir Atlas terrain tiles</title>
<p>Terrain tiles for <a href="https://hadoush86.github.io/Terroir-Atlas/">Terroir Atlas</a> ($N tiles). Copernicus DEM,
Sentinel-2 imagery, SoilGrids; sources and licences are listed in each tile's meta.json.</p>
EOF
touch "$OUT/.nojekyll"
du -sh "$OUT"
SIZE_MB=$(du -sm "$OUT" | cut -f1)
if [ "$SIZE_MB" -gt 950 ]; then echo "Tile site is ${SIZE_MB} MB: over the GitHub Pages 1 GB limit, aborting." >&2; exit 1; fi
[ "${1:-}" = "--dry-run" ] && { echo "dry run: tile site assembled in $OUT ($N tiles)"; exit 0; }
cd "$OUT"
git init -q -b gh-pages
git add -A
git -c user.name="$(git -C "$ROOT" config user.name || echo deploy)" -c user.email="$(git -C "$ROOT" config user.email || echo deploy@localhost)" \
  commit -q -m "Deploy Terroir Atlas terrain tiles ($N) from $(git -C "$ROOT" rev-parse --short HEAD)"
git push -f "$REMOTE" gh-pages:gh-pages
echo "Pushed $N tiles to $REMOTE gh-pages."
