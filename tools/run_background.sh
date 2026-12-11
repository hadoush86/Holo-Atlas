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
find data/web/tiles -maxdepth 1 -name "*.partial" -type d -mmin +30 -exec rm -rf {} + 2>/dev/null
start grape_verify "link_eu_grapes.py --resolve-only --verify" $PY -u pipeline/src/link_eu_grapes.py --resolve-only --verify
start fetch_specs  "src/fetch_specs.py" $PY -u pipeline/src/fetch_specs.py
for i in 0 1 2; do
  start "bake_batch_$i" "bake_tiles.py --shard $i/3" $PY -W ignore -u pipeline/src/bake_tiles.py --shard "$i/3" --skip-country FR
done
start bake_batch_fr "bake_tiles.py --country FR" $PY -W ignore -u pipeline/src/bake_tiles.py --country FR
