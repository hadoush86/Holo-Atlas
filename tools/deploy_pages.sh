#!/usr/bin/env bash
# Assemble the static site and force-push it to the orphan `gh-pages` branch (no history kept, so tile binaries never
# accumulate in git). GitHub Pages serves it once the repo owner sets Settings -> Pages -> Source = gh-pages (root).
# Usage: tools/deploy_pages.sh [--dry-run]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${TMPDIR:-/tmp}/terroir-atlas-site"
rm -rf "$OUT" && mkdir -p "$OUT/data"
cd "$ROOT"
python3 tools/tile_sites.py   # data/web/tile_sites.json: which tiles the second site serves
cp -r index.html manifest.webmanifest sw.js app vendor icons "$OUT/"
cp -r data/web data/regions data/grapes data/boundaries data/countries.json "$OUT/data/"
find "$OUT/data/web/tiles" -maxdepth 1 -name "*.partial" -exec rm -rf {} +   # tiles still being baked
# tiles served by the second site (tools/deploy_tiles.sh) stay out of this one
python3 tools/tile_sites.py --remote | while read -r t; do [ -n "$t" ] || continue; rm -rf "$OUT/data/web/tiles/$t"; done
touch "$OUT/.nojekyll"   # serve files as-is (no Jekyll processing)
du -sh "$OUT"
SIZE_MB=$(du -sm "$OUT" | cut -f1)
if [ "$SIZE_MB" -gt 950 ]; then echo "Site is ${SIZE_MB} MB: over the GitHub Pages 1 GB limit, aborting." >&2; exit 1; fi
[ "${1:-}" = "--dry-run" ] && { echo "dry run: site assembled in $OUT"; exit 0; }
REMOTE="$(git -C "$ROOT" remote get-url origin)"
cd "$OUT"
git init -q -b gh-pages
git add -A
git -c user.name="$(git -C "$ROOT" config user.name || echo deploy)" -c user.email="$(git -C "$ROOT" config user.email || echo deploy@localhost)" \
  commit -q -m "Deploy Terroir Atlas site from $(git -C "$ROOT" rev-parse --short HEAD)"
git push -f "$REMOTE" gh-pages:gh-pages
echo "Pushed gh-pages. Enable it once: Settings -> Pages -> Build and deployment -> Source: Deploy from a branch -> gh-pages / (root)."
