#!/bin/bash
# Re-run Nemotron's external inference after M07 and M05 have released the
# GPU. Serialized deliberately: the 191 bad rows came from two schedulers
# swapping the shared server concurrently.
set -uo pipefail
cd "$(dirname "$0")/.."
export MWS_PORT=8931 AGENT_LLM_PORT=8931
echo "waiting for M07 and M05 to finish..."
while pgrep -f "scripts/M07_polyguard.py" > /dev/null \
   || pgrep -f "scripts/M05_wildguard_independent.py" > /dev/null; do sleep 30; done
if [ -f common/server.pid ] && kill -0 "$(cat common/server.pid)" 2>/dev/null; then
  kill "$(cat common/server.pid)"; sleep 25
fi
NEMO_LORA=$(ls -d ${HF_HOME}/hub/models--nvidia--llama-3.1-nemoguard-8b-content-safety/snapshots/*/ | head -1)
echo "serving Nemotron (base + LoRA)"
bash common/serve.sh meta-llama/Llama-3.1-8B-Instruct 0.30 8192 "$NEMO_LORA" \
  > diagnostics/serve_nemo_redo.out 2>&1 \
  && python3 scripts/M08b_external_inference.py nemotron > diagnostics/M08_nemotron_redo.log 2>&1
echo "nemotron external rows: $(wc -l < predictions/external/nemotron.jsonl 2>/dev/null || echo 0)"
tail -3 diagnostics/M08_nemotron_redo.log
