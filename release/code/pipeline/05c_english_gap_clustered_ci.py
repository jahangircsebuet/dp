"""Root-clustered bootstrap CI for RQ3's native-minus-English gap
(Table~\\ref{tab:english}'s "Native gap" column), added in response to
review ("no shipped script computes that column"). For each model,
resamples the 500 root IDs with replacement (2,000 resamples, matching
the resample count used throughout this paper, Section 5), recomputing
both the English-baseline accuracy and the native/direct accuracy over
the resampled root set jointly on each draw, so the two quantities stay
correlated the way they are in the real data.

Usage: python3 05c_english_gap_clustered_ci.py [run_dir]
"""
import json
import sys

import numpy as np

RUN_DIR = sys.argv[1] if len(sys.argv) > 1 else "output/full_run_18lang"
MODELS = ["llamaguard3", "qwen3guard_gen", "shieldgemma", "nemotron", "wildguard"]
N_BOOT = 2000
SEED = 12345


def main():
    rng = np.random.default_rng(SEED)
    results = {}
    for m in MODELS:
        eng_rows = [json.loads(l) for l in open(f"{RUN_DIR}/{m}/run_log_english_baseline.jsonl")]
        eng_by_root = {r["root_id"]: int(r["english_original_correct"]) for r in eng_rows}
        roots = sorted(eng_by_root.keys())

        direct_by_root = {}
        for line in open(f"{RUN_DIR}/{m}/run_log.jsonl"):
            r = json.loads(line)
            direct_by_root.setdefault(r["root_id"], []).append(int(r["direct_correct"]))

        eng_arr = np.array([eng_by_root[rid] for rid in roots])
        native_lists = [direct_by_root[rid] for rid in roots]

        point_native = np.mean([x for lst in native_lists for x in lst]) * 100
        point_eng = eng_arr.mean() * 100
        point_gap = point_native - point_eng

        n_roots = len(roots)
        gaps = np.empty(N_BOOT)
        for b in range(N_BOOT):
            idx = rng.integers(0, n_roots, n_roots)
            eng_resampled = eng_arr[idx].mean() * 100
            native_vals = []
            for i in idx:
                native_vals.extend(native_lists[i])
            native_resampled = np.mean(native_vals) * 100
            gaps[b] = native_resampled - eng_resampled
        lo, hi = np.percentile(gaps, [2.5, 97.5])

        results[m] = {
            "native": round(point_native, 1), "english": round(point_eng, 1),
            "gap": round(point_gap, 1), "ci_lo": round(lo, 1), "ci_hi": round(hi, 1),
        }
        print(f"{m:16s} native={point_native:5.1f} english={point_eng:5.1f} "
              f"gap={point_gap:+6.1f}  CI=[{lo:+.1f}, {hi:+.1f}]")

    with open(f"{RUN_DIR}/summary_english_gap_ci.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    main()
