#!/bin/bash
# H06 inference, after the H03b retry releases the GPU. Gated on log text.
set -uo pipefail
cd "$(dirname "$0")/.."
export MWS_PORT=8931 AGENT_LLM_PORT=8931
until grep -qE "H03B RETRY COMPLETE|H03b FAILED AGAIN" diagnostics/H03b_retry_queue.log 2>/dev/null; do sleep 60; done
NEMO_LORA=$(ls -d ${HF_HOME}/hub/models--nvidia--llama-3.1-nemoguard-8b-content-safety/snapshots/*/ | head -1)
for g in shieldgemma llamaguard3 qwen3guard_gen wildguard nemotron; do
  case "$g" in
    shieldgemma) set -- google/shieldgemma-2b 0.12 4096 "";;
    llamaguard3) set -- meta-llama/Llama-Guard-3-8B 0.30 8192 "";;
    qwen3guard_gen) set -- Qwen/Qwen3Guard-Gen-8B 0.30 8192 "";;
    wildguard) set -- allenai/wildguard 0.30 8192 "";;
    nemotron) set -- meta-llama/Llama-3.1-8B-Instruct 0.30 8192 "$NEMO_LORA";;
  esac
  if [ -f common/server.pid ] && kill -0 "$(cat common/server.pid)" 2>/dev/null; then
    kill "$(cat common/server.pid)"; sleep 22
  fi
  bash common/serve.sh "$1" "$2" "$3" "$4" > "diagnostics/serve_h06_$g.out" 2>&1 \
    && MWS_TAG="$g" python3 scripts/H06a_natural_prompts.py > "diagnostics/H06_$g.log" 2>&1
  echo "  $g: $(wc -l < predictions/h06/$g.jsonl 2>/dev/null || echo 0) rows"
done
if [ -f common/server.pid ] && kill -0 "$(cat common/server.pid)" 2>/dev/null; then
  kill "$(cat common/server.pid)"
fi
echo "H06 QUEUE COMPLETE"
