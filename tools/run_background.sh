#!/usr/bin/env bash
# (Re)start the long-running Phase 4 jobs that are not already running. All jobs are resumable.
cd "$(dirname "$0")/.." || exit 1
PY=.venv/bin/python
start() { # name, pattern, command...
  local name=$1 pat=$2; shift 2
  if pgrep -f -- "$pat" >/dev/null; then echo "running: $name"; return; fi
  setsid nohup "$@" > "pipeline/raw/$name.log" 2>&1 < /dev/null &
  echo "started: $name"
}
# remove only stale partial tiles (untouched for 30 min); live workers keep writing to theirs
# a live worker writes into its claim every few minutes; the slowest tile so far took ~15 min
find data/web/tiles -maxdepth 1 -name "*.partial" -type d -mmin +120 -exec rm -rf {} + 2>/dev/null
start grape_verify "link_eu_grapes.py --resolve-only --verify" $PY -u pipeline/src/link_eu_grapes.py --resolve-only --verify
start fetch_specs  "src/fetch_specs.py" $PY -u pipeline/src/fetch_specs.py
# worker pool: every worker walks the whole plan and claims tiles atomically (mkdir of <tile>.partial). The work is
# network-bound (imagery, DEM, soil, Overpass), so more workers than CPUs help; each uses ~0.5 GB. BAKE_WORKERS overrides.
N=${BAKE_WORKERS:-7}
for i in $(seq 1 "$N"); do
  start "bake_worker_$i" "bake_tiles.py --worker $i" $PY -W ignore -u pipeline/src/bake_tiles.py --worker "$i"
done
