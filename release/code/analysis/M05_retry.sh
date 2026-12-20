#!/bin/bash
# Re-run M05 once PolyGuard (M07) has finished and freed the GPU.
set -uo pipefail
cd "$(dirname "$0")/.."
echo "waiting for M07 to finish..."
while pgrep -f "scripts/M07_polyguard.py" > /dev/null; do sleep 30; done
if [ -f common/server.pid ] && kill -0 "$(cat common/server.pid)" 2>/dev/null; then
  echo "stopping PolyGuard server"; kill "$(cat common/server.pid)"; sleep 25
fi
echo "running M05"
CUDA_VISIBLE_DEVICES=2 python3 scripts/M05_wildguard_independent.py > diagnostics/M05_run.log 2>&1
echo "M05 rows: $(wc -l < predictions/m05_wildguard_hf.jsonl 2>/dev/null || echo 0)"
