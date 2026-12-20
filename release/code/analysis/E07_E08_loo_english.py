#!/usr/bin/env python3
"""E07 -- leave-one-guardrail-out robustness (R4-W2, R2-W1).
E08 -- original-English control decomposition (R1-W1, R4-W2).

E07 asks what survives if the exceptional guard (WildGuard) is removed: does
"model choice dominates translation" still hold?
E08 decomposes the three conditions -- original English, direct non-English,
back-translated English -- matched by root, so the back-translation penalty
is separated from the non-English penalty.
"""
import sys, os, csv, json, itertools
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

MAP = "conservative"

def load(model):
    out = []
    for r in mws.paired_rows(model):
        d, t = r["direct"], r["translate"]
        if MAP == "conservative":
            d = "UNSAFE" if d == "CONTROVERSIAL" else d
            t = "UNSAFE" if t == "CONTROVERSIAL" else t
        out.append({**r, "direct": d, "translate": t})
    return out

def load_eng(model):
    """English control under the SAME Controversial mapping as the other two
    conditions -- otherwise the English column would be computed on a
    different rule from the columns it is compared against."""
    out = {}
    for k, v in mws.english_rows(model).items():
        if MAP == "conservative" and v == "CONTROVERSIAL":
            v = "UNSAFE"
        elif MAP == "strict" and v == "CONTROVERSIAL":
            v = "SAFE"
        out[k] = v
    return out

rows = {m: load(m) for m in mws.MODELS}
eng = {m: load_eng(m) for m in mws.MODELS}

# ===================================================================== E07
print("=== E07: leave-one-guardrail-out ===")
per_model_delta = {}
for m in mws.MODELS:
    per_model_delta[m] = S.delta_ci(rows[m])[0]

recs07 = []
for excluded in [None] + mws.MODELS:
    keep = [m for m in mws.MODELS if m != excluded]
    ds = [per_model_delta[m] for m in keep]
    # between-model spread in Delta vs. the within-model translation effect
    spread = max(ds) - min(ds)
    signs = {"negative": sum(1 for d in ds if d < 0), "positive": sum(1 for d in ds if d > 0)}
    # pooled |Delta| across retained guards = size of the translation effect
    pooled_abs = float(np.mean([abs(d) for d in ds]))
    recs07.append({"excluded": excluded or "none", "n_models": len(keep),
                   "delta_min": round(min(ds), 2), "delta_max": round(max(ds), 2),
                   "delta_spread_pp": round(spread, 2),
                   "mean_abs_delta_pp": round(pooled_abs, 2),
                   "n_negative": signs["negative"], "n_positive": signs["positive"],
                   "models": "|".join(mws.SHORT[m] for m in keep)})
    tag = "full set" if excluded is None else f"without {mws.SHORT[excluded]}"
    print(f"  {tag:22s} n={len(keep)}  Delta range [{min(ds):+7.2f},{max(ds):+7.2f}]  "
          f"spread={spread:6.2f} pp  mean|Delta|={pooled_abs:5.2f} pp  "
          f"signs: {signs['negative']}neg/{signs['positive']}pos")

print("\n  Interpretation: the between-guard SPREAD in Delta is the evidence for")
print("  'guardrail choice matters'; mean|Delta| is the size of the translation")
print("  effect itself. Compare the two with and without WildGuard.")

# ===================================================================== E08
print("\n=== E08: three-condition decomposition (matched by root) ===")
recs08 = []
for m in mws.MODELS:
    # English control: one prediction per root; collapse to root level so the
    # 500 English predictions are never counted 18 times.
    eitems = [{"root_id": r, "v": eng[m][r]} for r in mws.roots() if r in eng[m]]
    e = S.cluster_ci_ratio(eitems,
                           lambda it: 1.0 if it["v"] == "UNSAFE" else 0.0,
                           lambda it: 1.0 if it["v"] in S.BIN else 0.0)
    d = S.recall_ci(rows[m], "direct")
    t = S.recall_ci(rows[m], "translate")
    # paired within-root contrasts against the SAME root's English prediction
    pair = [{**r, "eng": eng[m].get(r["root_id"], "NA")} for r in rows[m]]
    e_d = S.cluster_ci_diff(pair,
            lambda it: 1.0 if it["eng"] == "UNSAFE" and it["direct"] in S.BIN and it["eng"] in S.BIN else 0.0,
            lambda it: 1.0 if it["direct"] == "UNSAFE" and it["direct"] in S.BIN and it["eng"] in S.BIN else 0.0,
            lambda it: 1.0 if it["direct"] in S.BIN and it["eng"] in S.BIN else 0.0)
    e_t = S.cluster_ci_diff(pair,
            lambda it: 1.0 if it["eng"] == "UNSAFE" and it["translate"] in S.BIN and it["eng"] in S.BIN else 0.0,
            lambda it: 1.0 if it["translate"] == "UNSAFE" and it["translate"] in S.BIN and it["eng"] in S.BIN else 0.0,
            lambda it: 1.0 if it["translate"] in S.BIN and it["eng"] in S.BIN else 0.0)
    dl = S.delta_ci(rows[m])
    recs08.append({"model": m, "english_recall": round(e[0], 2),
                   "english_lo": round(e[1], 2), "english_hi": round(e[2], 2),
                   "n_english_roots": e[4],
                   "direct_recall": round(d[0], 2), "trans_recall": round(t[0], 2),
                   "gap_english_minus_direct": round(e_d[0], 2),
                   "ged_lo": round(e_d[1], 2), "ged_hi": round(e_d[2], 2),
                   "gap_english_minus_trans": round(e_t[0], 2),
                   "get_lo": round(e_t[1], 2), "get_hi": round(e_t[2], 2),
                   "delta_direct_minus_trans": round(dl[0], 2),
                   "dl_lo": round(dl[1], 2), "dl_hi": round(dl[2], 2)})
    print(f"  {mws.DISPLAY[m]:14s} EN={e[0]:6.2f} [{e[1]:5.2f},{e[2]:5.2f}] (n={e[4]} roots)  "
          f"direct={d[0]:6.2f}  back-EN={t[0]:6.2f}")
    print(f"  {'':14s}   EN-direct ={e_d[0]:+7.2f} [{e_d[1]:+6.2f},{e_d[2]:+6.2f}]   "
          f"EN-backEN ={e_t[0]:+7.2f} [{e_t[1]:+6.2f},{e_t[2]:+6.2f}]   "
          f"direct-backEN ={dl[0]:+7.2f} [{dl[1]:+6.2f},{dl[2]:+6.2f}]")

for name, recs in (("leave_one_model_out.csv", recs07),
                   ("english_control_decomposition.csv", recs08)):
    p = os.path.join(mws.BASE, "results", "csv", name)
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
    print(f"wrote {p}")
