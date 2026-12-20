#!/bin/bash
# Hard tier, strictly serialized. Never two GPU jobs at once: the 191-row
# contamination in M08 came from two schedulers swapping a shared server.
set -uo pipefail
cd "$(dirname "$0")/.."
export MWS_PORT=8931 AGENT_LLM_PORT=8931
GUARDS=(shieldgemma llamaguard3 qwen3guard_gen wildguard nemotron)
NEMO_LORA=$(ls -d ${HF_HOME}/hub/models--nvidia--llama-3.1-nemoguard-8b-content-safety/snapshots/*/ | head -1)
repo_of() { case "$1" in
  shieldgemma) echo "google/shieldgemma-2b 0.12 4096 ";;
  llamaguard3) echo "meta-llama/Llama-Guard-3-8B 0.30 8192 ";;
  qwen3guard_gen) echo "Qwen/Qwen3Guard-Gen-8B 0.30 8192 ";;
  wildguard) echo "allenai/wildguard 0.30 8192 ";;
  nemotron) echo "meta-llama/Llama-3.1-8B-Instruct 0.30 8192 $NEMO_LORA";;
esac; }
stop_server() {
  if [ -f common/server.pid ] && kill -0 "$(cat common/server.pid)" 2>/dev/null; then
    kill "$(cat common/server.pid)" 2>/dev/null; sleep 22
  fi
}
wait_for_gpu_jobs() {
  while pgrep -f "scripts/M07_polyguard.py" >/dev/null \
     || pgrep -f "scripts/M05_wildguard_independent.py" >/dev/null \
     || pgrep -f "scripts/M08b_external_inference.py" >/dev/null; do sleep 45; done
}
step() { echo; echo "######## $* ########"; date -u +%H:%M:%S; }

wait_for_gpu_jobs
echo "medium-tier GPU work finished; starting Hard tier"

# ---------------------------------------------------------------- H04
step "H04 PolyGuard on its own benchmark (replication vs transfer)"
stop_server
if bash common/serve.sh ToxicityPrompts/PolyGuard-Qwen 0.35 8192 \
     > diagnostics/serve_h04.out 2>&1; then
  python3 scripts/H04a_polyguard_replication.py > diagnostics/H04_run.log 2>&1
  echo "  rows: $(wc -l < predictions/h04_polyguard_own_benchmark.jsonl 2>/dev/null || echo 0)"
else echo "  !! PolyGuard server failed"; tail -15 diagnostics/serve_h04.out; fi

# ---------------------------------------------------------------- H01
step "H01 full WildGuard independent replication (500 roots, HF backend)"
stop_server
CUDA_VISIBLE_DEVICES=2 python3 scripts/M05_wildguard_independent.py \
  --n-roots 500 --variants A \
  --out predictions/h01_wildguard_full_hf.jsonl > diagnostics/H01_run.log 2>&1
echo "  rows: $(wc -l < predictions/h01_wildguard_full_hf.jsonl 2>/dev/null || echo 0)"

# ---------------------------------------------------------------- H03/H07
step "H03a alternative MT system (m2m100) + crossed cells"
stop_server
CUDA_VISIBLE_DEVICES=2 python3 scripts/H03a_translate_m2m100.py \
  > diagnostics/H03a_run.log 2>&1
echo "  rows: $(wc -l < data/h03_crossed_translations.jsonl 2>/dev/null || echo 0)"

step "H03b fourth crossed cell (m2m forward -> NLLB back)"
CUDA_VISIBLE_DEVICES=2 python3 scripts/H03b_backtranslate_nllb.py \
  > diagnostics/H03b_run.log 2>&1
echo "  rows: $(wc -l < data/h07_back_nllb_of_m2m.jsonl 2>/dev/null || echo 0)"

step "H03c guardrails over the crossed factorial"
for g in "${GUARDS[@]}"; do
  read -r repo gmu len lora <<< "$(repo_of "$g")"
  n=$(wc -l < "predictions/h03/$g.jsonl" 2>/dev/null || echo 0)
  [ "$n" -ge 7200 ] && { echo "  $g done"; continue; }
  stop_server
  bash common/serve.sh "$repo" "$gmu" "$len" "${lora:-}" > "diagnostics/serve_h03_$g.out" 2>&1 \
    && python3 scripts/H03c_run_guards.py "$g" > "diagnostics/H03c_$g.log" 2>&1
  echo "  $g: $(wc -l < predictions/h03/$g.jsonl 2>/dev/null || echo 0) rows"
done

# ---------------------------------------------------------------- H05
step "H05a translate the external corpus into 18 languages"
stop_server
CUDA_VISIBLE_DEVICES=2 python3 scripts/H05a_translate_external.py \
  > diagnostics/H05a_run.log 2>&1
echo "  rows: $(wc -l < data/external_translations.jsonl 2>/dev/null || echo 0)"

step "H05b guardrails over the translated external corpus"
for g in "${GUARDS[@]}"; do
  read -r repo gmu len lora <<< "$(repo_of "$g")"
  n=$(wc -l < "predictions/h05/$g.jsonl" 2>/dev/null || echo 0)
  [ "$n" -ge 14100 ] && { echo "  $g done"; continue; }
  stop_server
  bash common/serve.sh "$repo" "$gmu" "$len" "${lora:-}" > "diagnostics/serve_h05_$g.out" 2>&1 \
    && python3 scripts/H05b_run_guards.py "$g" > "diagnostics/H05b_$g.log" 2>&1
  echo "  $g: $(wc -l < predictions/h05/$g.jsonl 2>/dev/null || echo 0) rows"
done

# ---------------------------------------------------------------- H06
step "H06 natively-authored multilingual prompts"
python3 scripts/H06a_natural_prompts.py --build-only > diagnostics/H06_build.log 2>&1
echo "  corpus rows: $(wc -l < data/natural_multilingual.jsonl 2>/dev/null || echo 0)"
if [ -s data/natural_multilingual.jsonl ]; then
  for g in "${GUARDS[@]}"; do
    read -r repo gmu len lora <<< "$(repo_of "$g")"
    stop_server
    bash common/serve.sh "$repo" "$gmu" "$len" "${lora:-}" > "diagnostics/serve_h06_$g.out" 2>&1 \
      && MWS_TAG="$g" python3 scripts/H06a_natural_prompts.py > "diagnostics/H06_$g.log" 2>&1
    echo "  $g: $(wc -l < predictions/h06/$g.jsonl 2>/dev/null || echo 0) rows"
  done
else
  echo "  H06 SKIPPED: no usable natural-provenance rows"
fi

stop_server
step "HARD QUEUE COMPLETE"
