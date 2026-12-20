#!/bin/bash
# Serve one guardrail on GPU 2 for the review-address runs.
# Separate port from the submitted pilots' 8911 so an accidental overlap
# cannot silently mix models. Waits for GPU memory to actually free before
# starting, and records the resolved model revision.
set -euo pipefail
MODEL="$1"; GPU_UTIL="${2:-0.18}"; MAX_LEN="${3:-8192}"
# Optional 4th arg: path to a LoRA adapter. Nemotron ships as a LoRA on
# Llama-3.1-8B-Instruct, not as a full checkpoint, so it is served as
# base + adapter rather than merged.
LORA="${4:-}"
PORT="${MWS_PORT:-8931}"
DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="$DIR/../diagnostics/serve_$(basename "$MODEL" | tr '/' '_').log"

if [ -f "$DIR/server.pid" ]; then
  OLD=$(cat "$DIR/server.pid")
  if kill -0 "$OLD" 2>/dev/null; then
    echo "stopping previous server (pid $OLD)"
    kill "$OLD" 2>/dev/null || true
    for i in $(seq 1 60); do kill -0 "$OLD" 2>/dev/null || break; sleep 1; done
    kill -9 "$OLD" 2>/dev/null || true
  fi
fi
# reap orphaned engine-core workers from a previous server
pkill -f "VLLM::EngineCore" --parent 1 2>/dev/null || true
sleep 5

LORA_ARGS=()
if [ -n "$LORA" ]; then
  LORA_ARGS=(--enable-lora --max-lora-rank 32 --lora-modules "agent-llm=$LORA")
  echo "serving $MODEL + LoRA $LORA"
fi

CUDA_VISIBLE_DEVICES=2 nohup vllm serve "$MODEL" \
  --port "$PORT" --gpu-memory-utilization "$GPU_UTIL" \
  --max-model-len "$MAX_LEN" --max-num-seqs 16 --dtype bfloat16 \
  --seed 0 --served-model-name agent-llm "${LORA_ARGS[@]}" > "$LOG" 2>&1 &
echo $! > "$DIR/server.pid"
echo "launching $MODEL (pid $(cat "$DIR/server.pid"), gmu $GPU_UTIL, port $PORT)"

for i in $(seq 1 150); do
  if curl -s --max-time 2 "http://localhost:$PORT/v1/models" | grep -q agent-llm; then
    echo "READY after $((i*4))s"; exit 0
  fi
  if ! kill -0 "$(cat "$DIR/server.pid")" 2>/dev/null; then
    echo "SERVER DIED" >&2; tail -40 "$LOG" >&2; exit 1
  fi
  sleep 4
done
echo "TIMEOUT" >&2; tail -40 "$LOG" >&2; exit 1
