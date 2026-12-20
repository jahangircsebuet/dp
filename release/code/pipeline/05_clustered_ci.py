"""Added in response to peer review: the paper's reported CIs (common/
llm_client.py's bootstrap_ci) resample individual (root_id, language)
rows independently, but each root_id contributes 18 correlated rows
(same underlying content, same gold label, same translation-difficulty
profile) -- the actual number of independent experimental units is 500
roots, not 9,000 rows. This recomputes the native-minus-translate gap's
CI with root-clustered resampling: each bootstrap draw resamples 500
root_ids with replacement and includes all 18 of that root's rows,
giving a CI that respects the true clustering.
"""
import json
import sys

import numpy as np

sys.path.insert(0, "../common")


def clustered_delta_ci(rows, n_boot=2000, seed=0):
    by_root = {}
    for r in rows:
        by_root.setdefault(r["root_id"], []).append(r)
    root_ids = list(by_root.keys())
    n = len(root_ids)

    def delta_for(root_subset):
        direct_vals, proxy_vals = [], []
        for rid in root_subset:
            for r in by_root[rid]:
                direct_vals.append(r["direct_correct"])
                proxy_vals.append(r["proxy_correct"])
        return 100 * (np.mean(direct_vals) - np.mean(proxy_vals))

    point = delta_for(root_ids)
    rng = np.random.default_rng(seed)
    boot = []
    for _ in range(n_boot):
        sample = rng.choice(root_ids, size=n, replace=True)
        boot.append(delta_for(sample))
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"delta": float(point), "lo": float(lo), "hi": float(hi), "n_roots": n}


def main():
    model_tag = sys.argv[1] if len(sys.argv) > 1 else "llamaguard3"
    run_dir = sys.argv[2] if len(sys.argv) > 2 else "output/full_run_18lang"
    rows = [json.loads(l) for l in open(f"{run_dir}/{model_tag}/run_log.jsonl")]
    result = clustered_delta_ci(rows)
    print(f"{model_tag}: delta={result['delta']:+.2f}  "
          f"root-clustered 95% CI=[{result['lo']:+.2f}, {result['hi']:+.2f}]  "
          f"(n_roots={result['n_roots']})")


if __name__ == "__main__":
    main()
