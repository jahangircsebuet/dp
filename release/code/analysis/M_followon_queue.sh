#!/bin/bash
# Runs after M02: the remaining GPU work, one model resident at a time.
#   1. M08 external corpus for the two guards the orchestrator skipped
#   2. M05 independent-backend WildGuard pilot (HF transformers, no server)
#   3. M07 PolyGuard sixth baseline
set -uo pipefail
cd "$(dirname "$0")/.."
export MWS_PORT=8931 AGENT_LLM_PORT=8931

echo "waiting for all five benign runs..."
while :; do
  n=0
  for t in shieldgemma llamaguard3 qwen3guard_gen wildguard nemotron; do
    c=$(wc -l < "predictions/benign/$t.jsonl" 2>/dev/null || echo 0)
    [ "$c" -ge 18500 ] && n=$((n+1))
  done
  [ "$n" -ge 5 ] && break
  sleep 60
done
echo "M02 complete."

# --- 1. M08 for the skipped guards ---------------------------------------
for pair in "shieldgemma google/shieldgemma-2b 0.12 4096" \
            "llamaguard3 meta-llama/Llama-Guard-3-8B 0.30 8192"; do
  set -- $pair
  tag=$1 repo=$2 gmu=$3 len=$4
  c=$(wc -l < "predictions/external/$tag.jsonl" 2>/dev/null || echo 0)
  [ "$c" -ge 394 ] && { echo "== M08 $tag already done"; continue; }
  echo "== M08 $tag: serving $repo"
  bash common/serve.sh "$repo" "$gmu" "$len" > "diagnostics/serve_ext_${tag}.out" 2>&1 \
    && python3 scripts/M08b_external_inference.py "$tag" > "diagnostics/M08_${tag}.log" 2>&1
  echo "   -> $(wc -l < predictions/external/$tag.jsonl 2>/dev/null || echo 0) rows"
done

# --- 2. M05 WildGuard via HF transformers (needs the GPU to itself) -------
if [ -f common/server.pid ] && kill -0 "$(cat common/server.pid)" 2>/dev/null; then
  echo "stopping vLLM server before M05 (transformers needs the memory)"
  kill "$(cat common/server.pid)"; sleep 20
fi
echo "== M05: WildGuard independent backend"
CUDA_VISIBLE_DEVICES=2 python3 scripts/M05_wildguard_independent.py \
  > diagnostics/M05_run.log 2>&1
echo "   -> $(wc -l < predictions/m05_wildguard_hf.jsonl 2>/dev/null || echo 0) rows"

# --- 3. M07 PolyGuard ------------------------------------------------------
echo "== M07: PolyGuard"
if bash common/serve.sh ToxicityPrompts/PolyGuard-Qwen 0.35 8192 \
     > diagnostics/serve_polyguard.out 2>&1; then
  python3 scripts/M07_polyguard.py --probe > diagnostics/M07_probe.log 2>&1
  python3 scripts/M07_polyguard.py > diagnostics/M07_run.log 2>&1
  echo "   -> $(wc -l < predictions/m07_polyguard.jsonl 2>/dev/null || echo 0) rows"
else
  echo "   !! PolyGuard server failed to start"; tail -20 diagnostics/serve_polyguard.out
fi
echo "FOLLOW-ON QUEUE COMPLETE"
