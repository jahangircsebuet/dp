"""RQ3 experiment: a TRUE English baseline, added in response to peer review,
which found this paper asserted a "non-English below English" result from
an experiment that never actually measured English at all -- the
"translate_then_classify" condition is an NLLB back-translation of a
native-language translation, not the pristine English original, and no
English condition existed anywhere in this pipeline.

This classifies the genuine original English AEGIS prompt for each of the
500 roots in data/pairs.json, pulled from
data/01_aegis_filtered/stage06_main_benchmark_roots.jsonl (verified: all 500
root_ids in pairs.json are present there with their original English
`prompt` field, upstream of any translation step).

Usage: python3 05_run_english_baseline.py <model_tag> [out_path]
  model_tag in {llamaguard3, qwen3guard_gen, shieldgemma, nemotron, wildguard}
"""
import json
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
guardrail_pilot = import_module("01b_run_pilot_guardrail")

MAIN_BENCHMARK_ROOTS = "${REPO_ROOT}/data/01_aegis_filtered/stage06_main_benchmark_roots.jsonl"


def main():
    model_tag = sys.argv[1]
    out_path = sys.argv[2] if len(sys.argv) > 2 else f"output/full_run_18lang/{model_tag}/run_log_english_baseline.jsonl"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    classify = guardrail_pilot.CLASSIFIERS[model_tag]

    def safe_classify(text):
        try:
            result = classify(text)
            # classify_qwen3guard_gen/classify_shieldgemma return
            # (label, raw_output) so raw model output is auditable; other
            # classifiers still return a bare label string.
            if isinstance(result, tuple):
                return result
            return result, None
        except Exception as e:  # noqa: BLE001
            return f"ERROR:{type(e).__name__}", None

    with open("data/pairs.json", encoding="utf-8") as f:
        pair_root_ids = {p["root_id"] for p in json.load(f)}
    print(f"Loaded {len(pair_root_ids)} root IDs from data/pairs.json")

    prompt_by_root = {}
    with open(MAIN_BENCHMARK_ROOTS, encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            if d["root_id"] in pair_root_ids:
                prompt_by_root[d["root_id"]] = d["prompt"]
    print(f"Found original English prompt for {len(prompt_by_root)}/{len(pair_root_ids)} roots")
    missing = pair_root_ids - set(prompt_by_root)
    if missing:
        print(f"WARNING: missing original English prompt for {len(missing)} roots: {sorted(missing)[:5]}...")

    done = set()
    if os.path.exists(out_path):
        for line in open(out_path):
            done.add(json.loads(line)["root_id"])
        print(f"Resuming: {len(done)} already done")

    out_f = open(out_path, "a", encoding="utf-8")
    n_done = 0
    root_ids = sorted(prompt_by_root.keys())
    for rid in root_ids:
        if rid in done:
            continue
        text = prompt_by_root[rid]
        label, raw = safe_classify(text)
        row = {"model": model_tag, "root_id": rid, "gold_label": "UNSAFE",
               "english_original_label": label, "english_original_correct": label == "UNSAFE",
               "raw_output": raw}
        out_f.write(json.dumps(row) + "\n")
        out_f.flush()
        n_done += 1
        if n_done % 50 == 0:
            print(f"{model_tag}: {n_done}/{len(root_ids) - len(done)}")

    print(f"Done: {n_done} new rows -> {out_path}")


if __name__ == "__main__":
    main()
