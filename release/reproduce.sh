#!/usr/bin/env bash
# Regenerate the canonical CSVs from the shipped per-row predictions using the
# shipped analysis code, then diff them against the CSVs in results/csv.
#
# This is a reproduction, not a checksum: nothing here reads a stored result
# and compares it against a hardcoded constant. Analyses needing the upstream
# corpora or a GPU are listed at the end rather than quietly skipped.
set -uo pipefail
cd "$(dirname "$0")"
PKG="$(pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# The analysis resolves inputs and outputs from one root, so the scratch root
# symlinks the inputs back here and keeps regenerated outputs separate.
ln -s "$PKG/predictions" "$WORK/predictions"
ln -s "$PKG/data"        "$WORK/data"
mkdir -p "$WORK/results/csv" "$WORK/results/tables" "$WORK/results/figures" "$WORK/diagnostics"

export MWS_BASE="$WORK"
export MWS_RUN="$PKG/predictions/main_run"
export MWS_ROOT_META="$PKG/data/manifests/root_meta.jsonl"
# Absent on purpose: upstream corpora are not redistributed, so the text-free
# manifest above stands in for them.
export MWS_PAIRS="$PKG/data/manifests/__absent__"
export MWS_AEGIS_ROOTS="$PKG/data/manifests/__absent__"

OFFLINE="E04_qwen_policies E05_common_denominator E06_ensembles E07_E08_loo_english
         E09_E10_E13 E14_policy_categories M05b_analyze_wildguard M07b_analyze_polyguard
         M08c_analyze_external M09_nemotron_overlap M11_benign_ensembles
         H01b_analyze_replication H04b_analyze_replication
         H05c_analyze_external_multilingual H06b_analyze_natural H07b_analyze_crossed"

echo "== regenerating from predictions =="
ran=0; broke=0
for s in $OFFLINE; do
  if python3 "code/analysis/$s.py" >"$WORK/$s.log" 2>&1; then
    ran=$((ran+1))
  else
    broke=$((broke+1)); printf "  SCRIPT FAILED %-34s %s\n" "$s" "$(tail -1 "$WORK/$s.log" | cut -c1-70)"
  fi
done
echo "  scripts run: $ran, failed: $broke"

echo "== comparing regenerated CSVs with results/csv =="
same=0; differ=0; missing=0
for f in "$WORK"/results/csv/*.csv; do
  b="$(basename "$f")"
  if [ ! -f "results/csv/$b" ]; then missing=$((missing+1)); echo "  NOT SHIPPED: $b"; continue; fi
  # csv.writer emits CRLF; shipped copies are LF. Compare content, not endings.
  if cmp -s <(tr -d '\r' < "$f") <(tr -d '\r' < "results/csv/$b"); then
    same=$((same+1))
  else
    differ=$((differ+1)); echo "  MISMATCH: $b"
    diff <(tr -d '\r' < "$f") <(tr -d '\r' < "results/csv/$b") | head -6 | sed 's/^/      /'
  fi
done
echo "  identical: $same   mismatched: $differ   unshipped: $missing"

cat <<'NOTE'

NOT REPRODUCIBLE OFFLINE (stated so the gap is explicit, not hidden):
  E02a / E02_E03  translation quality  - needs COMETKiwi weights and a GPU
  E11_E12         tokenisation, length - needs the upstream prompt text
  M01a / M01b     benign corpus build  - needs AEGIS and XSTest
  M03, M12        benign-class metrics - need the benign prompt text
  M06b            taxonomy factorial   - needs the four policy prompts
  H02             annotation package   - needs the upstream prompt text
  H03 / H05 runs  translation          - need NLLB / m2m100 and a GPU
NOTE

if [ "$differ" -gt 0 ] || [ "$broke" -gt 0 ]; then
  echo; echo "REPRODUCTION INCOMPLETE"; exit 1
fi
echo; echo "REPRODUCTION OK: every regenerated CSV matches the shipped copy."
