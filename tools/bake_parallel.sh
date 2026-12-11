#!/usr/bin/env bash
# Run N detached batch-bake workers (disjoint shards). Logs: pipeline/raw/bake_batch_<i>.log
cd "$(dirname "$0")/.." || exit 1
N=${1:-3}; shift || true
for i in $(seq 0 $((N - 1))); do
  setsid nohup .venv/bin/python -u pipeline/src/bake_tiles.py --shard "$i/$N" "$@" > "pipeline/raw/bake_batch_$i.log" 2>&1 < /dev/null &
done
echo "started $N workers"
