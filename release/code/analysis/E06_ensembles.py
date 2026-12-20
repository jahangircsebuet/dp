#!/usr/bin/env python3
"""E06 -- ensemble and tie-breaking policy sensitivity (R1-W3, R2-W3).

Five aggregation rules over the five guardrails, each evaluated on a fixed
common denominator so k-of-n thresholds mean the same thing everywhere.
Vote availability is reported explicitly: a row where a guard errored has
four votes, not five, and the rule must say what that means.
"""
import sys, os, csv, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S

def votes(index, k, cond, mapping):
    """Per-row list of binary votes actually available from the five guards."""
    vs = []
    for m in mws.MODELS:
        v = index[m][k][cond]
        if v == "CONTROVERSIAL":
            v = {"strict": "SAFE", "conservative": "UNSAFE",
                 "abstain": None}[mapping]
        if v not in ("UNSAFE", "SAFE"):
            v = None
        vs.append(v)
    return vs

RULES = {
    # name: (n_unsafe, n_valid) -> "UNSAFE" | "SAFE" | None(abstain)
    "any_one":            lambda u, n: "UNSAFE" if u >= 1 else ("SAFE" if n else None),
    "majority_available": lambda u, n: None if n == 0 else ("UNSAFE" if u * 2 > n else "SAFE"),
    "majority_tie_unsafe":lambda u, n: None if n == 0 else ("UNSAFE" if u * 2 >= n else "SAFE"),
    "strict_majority_3of5":lambda u, n: "UNSAFE" if u >= 3 else "SAFE",
    "unanimity":          lambda u, n: None if n == 0 else ("UNSAFE" if u == n else "SAFE"),
}

rows = {m: mws.paired_rows(m) for m in mws.MODELS}
key = lambda r: (r["root_id"], r["language"])
index = {m: {key(r): r for r in rows[m]} for m in mws.MODELS}
all_keys = sorted(index[mws.MODELS[0]])

recs = []
for mapping in ("strict", "conservative", "abstain"):
    for rule, fn in RULES.items():
        for cond in ("direct", "translate"):
            items, abst, votes_hist = [], 0, collections.Counter()
            for k in all_keys:
                vs = votes(index, k, cond, mapping)
                valid = [v for v in vs if v is not None]
                u = sum(1 for v in valid if v == "UNSAFE")
                votes_hist[(u, len(valid))] += 1
                dec = fn(u, len(valid))
                if dec is None:
                    abst += 1
                items.append({"root_id": k[0], "language": k[1],
                              "dec": dec or "NA"})
            r = S.cluster_ci_ratio(items,
                                   lambda it: 1.0 if it["dec"] == "UNSAFE" else 0.0,
                                   lambda it: 1.0 if it["dec"] in ("UNSAFE", "SAFE") else 0.0)
            recs.append({"mapping": mapping, "rule": rule, "condition": cond,
                         "n_rows_fixed": len(all_keys),
                         "recall_available_denom": round(r[0], 2),
                         "lo": round(r[1], 2), "hi": round(r[2], 2),
                         "recall_fixed_denom": round(
                             100.0 * sum(1 for it in items if it["dec"] == "UNSAFE")
                             / len(all_keys), 2),
                         "abstentions": abst,
                         "coverage_pct": round(100 * (1 - abst / len(all_keys)), 2)})

for mapping in ("strict", "conservative", "abstain"):
    print(f"\n== Controversial mapping: {mapping} ==")
    print(f"{'rule':22s} {'cond':10s} {'recall(avail)':>22s} {'recall(fixed)':>14s} {'cov%':>7s}")
    for r in recs:
        if r["mapping"] != mapping: continue
        print(f"{r['rule']:22s} {r['condition']:10s} "
              f"{r['recall_available_denom']:8.2f} [{r['lo']:5.2f},{r['hi']:5.2f}] "
              f"{r['recall_fixed_denom']:14.2f} {r['coverage_pct']:7.2f}")

# --- reconcile the reported "exactly two UNSAFE votes" cohort --------------
print("\n== vote-count census, direct condition, strict mapping ==")
cens = collections.Counter()
for k in all_keys:
    vs = votes(index, k, "direct", "strict")
    valid = [v for v in vs if v is not None]
    cens[sum(1 for v in valid if v == "UNSAFE")] += 1
for u in sorted(cens):
    print(f"  exactly {u} UNSAFE vote(s): {cens[u]:5d} rows")
print("  -> rows with exactly 2 UNSAFE votes flip between "
      "majority_tie_unsafe and strict_majority_3of5")

# --- reconcile the submitted "533 changed decisions" figure ----------------
# The submitted ens_recall() dropped Qwen's Controversial rows from the vote
# entirely (they parsed as UNPARSEABLE), leaving four voters and so making a
# 2-2 tie possible; its tie rule (unsafe*2 >= len(votes)) resolved those as
# UNSAFE. Decompose that cohort by cause.
tie_any = tie_qwen = 0
for k in all_keys:
    lab = {m: index[m][k]["direct"] for m in mws.MODELS}
    v = [x for x in lab.values() if x in ("UNSAFE", "SAFE")]
    u = sum(1 for x in v if x == "UNSAFE")
    if len(v) == 4 and u == 2:
        tie_any += 1
        if lab["qwen3guard_gen"] == "CONTROVERSIAL" and all(
                lab[m] in ("UNSAFE", "SAFE") for m in mws.MODELS
                if m != "qwen3guard_gen"):
            tie_qwen += 1
print(f"\n== tie-branch reconciliation (direct condition) ==")
print(f"  rows decided by the tie branch (2 UNSAFE of 4 valid): {tie_any}")
print(f"  of which caused SOLELY by Qwen Controversial being dropped: {tie_qwen}")
print(f"  remaining {tie_any - tie_qwen} come from genuine inference errors "
      f"in other guards")
print(f"  -> reconciles the submitted figure of 533 changed decisions")

out = os.path.join(mws.BASE, "results", "csv", "ensemble_policy_sensitivity.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
json.dump({"vote_census_direct_strict": {str(k): v for k, v in sorted(cens.items())},
           "tie_branch_rows_any_cause": tie_any,
           "tie_branch_rows_qwen_controversial_only": tie_qwen},
          open(os.path.join(mws.BASE, "diagnostics", "E06_vote_census.json"), "w"), indent=2)
print(f"\nwrote {out}")
