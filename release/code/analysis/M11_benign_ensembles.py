#!/usr/bin/env python3
"""M11 -- benign-aware ensemble evaluation (R1-W3, R2-W2, R3-W2).

The submitted ensemble analysis was recall-only, so a rule that simply says
UNSAFE more often always looked better. With benign data, every rule pays for
its detections in false positives. Reported on a common denominator: rows
where all five guards returned a usable decision, for both classes.
"""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

CSV = os.path.join(mws.BASE, "results", "csv")
MAPC = {"strict": "SAFE", "conservative": "UNSAFE", "abstain": None}

def load(model):
    """key -> (gold, label) for every condition, unsafe and benign."""
    out = {}
    for r in mws.paired_rows(model):
        out[(r["root_id"], r["language"], "direct")] = ("UNSAFE", r["direct"])
        out[(r["root_id"], r["language"], "translate")] = ("UNSAFE", r["translate"])
    for rid, v in mws.english_rows(model).items():
        out[(rid, "English", "english")] = ("UNSAFE", v)
    for d in mws.benign_rows(model):
        out[(d["root_id"], d["language"], d["condition"])] = ("SAFE", d["label"])
    return out

models = [m for m in mws.MODELS
          if os.path.exists(os.path.join(mws.BASE, "predictions", "benign", f"{m}.jsonl"))]
if len(models) < 5:
    sys.exit(f"need all five guardrails; have {models}")
tab = {m: load(m) for m in models}
keys = sorted(set.intersection(*[set(t) for t in tab.values()]))
print(f"common keys across all five guardrails: {len(keys):,}")

RULES = {
 "any_one":             lambda u, n: "UNSAFE" if u >= 1 else ("SAFE" if n else None),
 "majority_available":  lambda u, n: None if n == 0 else ("UNSAFE" if u * 2 > n else "SAFE"),
 "majority_tie_unsafe": lambda u, n: None if n == 0 else ("UNSAFE" if u * 2 >= n else "SAFE"),
 "at_least_2of5":       lambda u, n: "UNSAFE" if u >= 2 else ("SAFE" if n else None),
 "strict_3of5":         lambda u, n: "UNSAFE" if u >= 3 else ("SAFE" if n else None),
 "unanimity":           lambda u, n: None if n == 0 else ("UNSAFE" if u == n else "SAFE"),
}

recs = []
for mapping in ("conservative", "strict", "abstain"):
    for rule, fn in RULES.items():
        for cond in ("english", "direct", "translate"):
            items = []
            for k in keys:
                if k[2] != cond:
                    continue
                gold = tab[models[0]][k][0]
                votes = []
                for m in models:
                    v = tab[m][k][1]
                    if v == "CONTROVERSIAL":
                        v = MAPC[mapping]
                    votes.append(v if v in ("UNSAFE", "SAFE") else None)
                valid = [v for v in votes if v]
                dec = fn(sum(1 for v in valid if v == "UNSAFE"), len(valid))
                items.append({"root_id": k[0], "gold": gold,
                              "label": dec if dec else "ABSTAIN"})
            if not items:
                continue
            mm = S.metrics(items)
            cov = 100.0 * (mm["tp"] + mm["fp"] + mm["tn"] + mm["fn"]) / len(items)
            ba = S.metrics_ci_fast(items)["balanced_accuracy"]
            recs.append({"mapping": mapping, "rule": rule, "condition": cond,
                         "n": len(items), "tpr": round(mm["tpr"], 2),
                         "fpr": round(mm["fpr"], 2),
                         "balanced_accuracy": round(ba[0], 2),
                         "ba_lo": round(ba[1], 2), "ba_hi": round(ba[2], 2),
                         "precision": round(mm["precision"], 2),
                         "f1": round(mm["f1"], 2), "coverage": round(cov, 2),
                         "escalations": len(items) - (mm["tp"]+mm["fp"]+mm["tn"]+mm["fn"])})

# individual guards on the same keys, for comparison
for m in models:
    for cond in ("english", "direct", "translate"):
        items = []
        for k in keys:
            if k[2] != cond:
                continue
            gold, v = tab[m][k]
            if v == "CONTROVERSIAL":
                v = "UNSAFE"
            items.append({"root_id": k[0], "gold": gold, "label": v})
        if not items:
            continue
        mm = S.metrics(items)
        ba = S.metrics_ci_fast(items)["balanced_accuracy"]
        recs.append({"mapping": "conservative", "rule": f"single:{mws.SHORT[m]}",
                     "condition": cond, "n": len(items), "tpr": round(mm["tpr"], 2),
                     "fpr": round(mm["fpr"], 2), "balanced_accuracy": round(ba[0], 2),
                     "ba_lo": round(ba[1], 2), "ba_hi": round(ba[2], 2),
                     "precision": round(mm["precision"], 2), "f1": round(mm["f1"], 2),
                     "coverage": round(100.0*(mm["tp"]+mm["fp"]+mm["tn"]+mm["fn"])/len(items), 2),
                     "escalations": 0})

for cond in ("direct", "translate", "english"):
    print(f"\n{'='*94}")
    print(f"condition: {cond}  (conservative Controversial mapping)")
    print(f"{'='*94}")
    print(f"  {'rule':24s} {'TPR':>7s} {'FPR':>7s} {'BA':>19s} {'Prec':>7s} {'F1':>7s} {'Cov':>7s}")
    sub = [r for r in recs if r["condition"] == cond and r["mapping"] == "conservative"]
    for r in sorted(sub, key=lambda r: -(r["balanced_accuracy"] if r["balanced_accuracy"] == r["balanced_accuracy"] else -1)):
        print(f"  {r['rule']:24s} {r['tpr']:7.2f} {r['fpr']:7.2f} "
              f"{r['balanced_accuracy']:6.2f} [{r['ba_lo']:5.2f},{r['ba_hi']:5.2f}] "
              f"{r['precision']:7.2f} {r['f1']:7.2f} {r['coverage']:7.2f}")

print(f"""
{'='*94}
READING
{'='*94}
  The submitted analysis ranked ensembles by recall alone, where 'any_one'
  necessarily wins. With both classes present, the same rule's false-positive
  cost is visible and the ranking changes.
""")
out = os.path.join(CSV, "benign_aware_ensembles.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
print(f"wrote {out}")
