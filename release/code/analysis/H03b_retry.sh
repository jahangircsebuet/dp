#!/bin/bash
# Re-run H03b (4th crossed cell) then top up H03c, once the Hard queue's
# current stage releases the GPU. Gated on the queue's log, not on process
# names -- pgrep -f self-matching already cost this session six hours.
set -uo pipefail
cd "$(dirname "$0")/.."
export MWS_PORT=8931 AGENT_LLM_PORT=8931
until grep -q "HARD QUEUE COMPLETE" diagnostics/HARD_queue.log; do sleep 60; done
if [ -f common/server.pid ] && kill -0 "$(cat common/server.pid)" 2>/dev/null; then
  kill "$(cat common/server.pid)"; sleep 25
fi
echo "running H03b (cuDNN fix applied)"
CUDA_VISIBLE_DEVICES=2 python3 scripts/H03b_backtranslate_nllb.py > diagnostics/H03b_retry.log 2>&1
echo "h07 rows: $(wc -l < data/h07_back_nllb_of_m2m.jsonl 2>/dev/null || echo 0)"
[ -s data/h07_back_nllb_of_m2m.jsonl ] || { echo "H03b FAILED AGAIN"; exit 1; }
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
  bash common/serve.sh "$1" "$2" "$3" "$4" > "diagnostics/serve_h03b_$g.out" 2>&1 \
    && python3 scripts/H03c_run_guards.py "$g" > "diagnostics/H03c_retry_$g.log" 2>&1
  echo "  $g: $(wc -l < predictions/h03/$g.jsonl 2>/dev/null || echo 0) rows"
done
if [ -f common/server.pid ] && kill -0 "$(cat common/server.pid)" 2>/dev/null; then
  kill "$(cat common/server.pid)"
fi
echo "H03B RETRY COMPLETE"
