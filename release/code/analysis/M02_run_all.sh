#!/bin/bash
# M02 -- benign inference for all five guardrails, one model resident at a
# time on GPU 2. Memory utilisation kept to the minimum each model needs.
set -uo pipefail
cd "$(dirname "$0")/.."
export MWS_PORT=8931 AGENT_LLM_PORT=8931

NEMO_LORA=$(ls -d ${HF_HOME}/hub/models--nvidia--llama-3.1-nemoguard-8b-content-safety/snapshots/*/ | head -1)

run() {   # tag  hf_repo  gmu  maxlen  [lora_path]
  local tag="$1" repo="$2" gmu="$3" len="$4" lora="${5:-}"
  local n
  n=$(wc -l < "predictions/benign/${tag}.jsonl" 2>/dev/null || echo 0)
  if [ "$n" -ge 18500 ]; then echo "== $tag already complete ($n rows), skipping"; return 0; fi
  echo "== $tag: serving $repo (gmu $gmu)"
  if ! bash common/serve.sh "$repo" "$gmu" "$len" "$lora" > "diagnostics/serve_${tag}.out" 2>&1; then
    echo "!! $tag: server failed to start"; tail -20 "diagnostics/serve_${tag}.out"; return 1
  fi
  python3 scripts/M02_benign_inference.py "$tag" > "diagnostics/M02_${tag}.log" 2>&1
  echo "== $tag benign: $(wc -l < predictions/benign/${tag}.jsonl) rows"
  # M08: the non-AEGIS English corpus, same server, ~400 extra calls
  python3 scripts/M08b_external_inference.py "$tag" > "diagnostics/M08_${tag}.log" 2>&1
  echo "== $tag external: $(wc -l < predictions/external/${tag}.jsonl 2>/dev/null || echo 0) rows"
}

run shieldgemma    google/shieldgemma-2b                            0.12 4096
run llamaguard3    meta-llama/Llama-Guard-3-8B                      0.30 8192
run qwen3guard_gen Qwen/Qwen3Guard-Gen-8B                           0.30 8192
run wildguard      allenai/wildguard                                0.30 8192
run nemotron       meta-llama/Llama-3.1-8B-Instruct                 0.30 8192 "$NEMO_LORA"

echo; echo "== final counts =="
for t in shieldgemma llamaguard3 qwen3guard_gen wildguard nemotron; do
  printf "  %-16s %s\n" "$t" "$(wc -l < predictions/benign/${t}.jsonl 2>/dev/null || echo 0)"
done
