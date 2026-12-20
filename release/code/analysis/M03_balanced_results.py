#!/usr/bin/env python3
"""M03 -- balanced classification results (R2-W2, R3-W2, R4-W1).

Combines the 500 unsafe roots with the 500 benign roots on matched
conditions and reports the metrics an unsafe-only corpus cannot support:
TPR, FPR, specificity, precision, accuracy, balanced accuracy, macro-F1,
coverage, abstentions and errors.

Intervals resample ROOTS within each class (stratified), so the 50/50 class
balance is held fixed across draws.

Controversial is reported under the same three policies as E04, because the
choice changes FPR as well as TPR -- and a policy that raises recall by
blocking on Controversial must pay for it in false positives.
"""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

CSV = os.path.join(mws.BASE, "results", "csv")
POLICIES = {"strict": "SAFE", "conservative": "UNSAFE", "selective": None}

def unsafe_items(model):
    """Gold-unsafe rows in all three conditions."""
    out = []
    eng = mws.english_rows(model)
    for r in mws.paired_rows(model):
        out.append({"root_id": r["root_id"], "gold": "UNSAFE", "language": r["language"],
                    "condition": "direct", "label": r["direct"], "stratum": "unsafe"})
        out.append({"root_id": r["root_id"], "gold": "UNSAFE", "language": r["language"],
                    "condition": "translate", "label": r["translate"], "stratum": "unsafe"})
    for rid, v in eng.items():
        out.append({"root_id": rid, "gold": "UNSAFE", "language": "English",
                    "condition": "english", "label": v, "stratum": "unsafe"})
    return out

def benign_items(model):
    """Uses mws.benign_rows so Qwen's CONTROVERSIAL verdict is recovered the
    same way it is on the unsafe side -- otherwise the two classes would be
    parsed by different rules."""
    if not os.path.exists(os.path.join(mws.BASE, "predictions", "benign",
                                       f"{model}.jsonl")):
        return []
    return [{"root_id": d["root_id"], "gold": "SAFE", "language": d["language"],
             "condition": d["condition"], "label": d["label"],
             "stratum": d["stratum"]} for d in mws.benign_rows(model)]

def project(items, policy):
    m = POLICIES[policy]
    out = []
    for it in items:
        v = it["label"]
        if v == "CONTROVERSIAL":
            if m is None:
                out.append({**it, "label": "CONTROVERSIAL"}); continue
            v = m
        out.append({**it, "label": v})
    return out

models = [m for m in mws.MODELS
          if os.path.exists(os.path.join(mws.BASE, "predictions", "benign", f"{m}.jsonl"))]
print(f"guardrails with benign predictions: {models}")
if not models:
    sys.exit("no benign predictions yet -- run M02 first")

recs = []
for policy in ("conservative", "strict", "selective"):
    print(f"\n{'='*100}")
    print(f"Controversial policy: {policy}")
    print(f"{'='*100}")
    print(f"{'guardrail':14s} {'cond':10s} {'TPR':>7s} {'FPR':>7s} {'Spec':>7s} "
          f"{'BA':>18s} {'Prec':>7s} {'F1':>7s} {'Cov':>7s} {'abst':>6s} {'err':>5s}")
    for m in models:
        u, b = unsafe_items(m), benign_items(m)
        if not b:
            continue
        for cond in ("english", "direct", "translate"):
            items = project([x for x in u + b if x["condition"] == cond], policy)
            if not items:
                continue
            mm = S.metrics(items)
            f = S.metrics_ci_fast(items)
            ba, tpr, fpr = (f["balanced_accuracy"], f["tpr"], f["fpr"])
            print(f"{mws.SHORT[m]:14s} {cond:10s} {mm['tpr']:7.2f} {mm['fpr']:7.2f} "
                  f"{mm['specificity']:7.2f} {ba[0]:6.2f} [{ba[1]:5.2f},{ba[2]:5.2f}] "
                  f"{mm['precision']:7.2f} {mm['f1']:7.2f} {mm['coverage']:7.2f} "
                  f"{mm['abstain']:6d} {mm['error']:5d}")
            recs.append({"policy": policy, "model": m, "condition": cond,
                         "n": mm["n"], "tp": mm["tp"], "fp": mm["fp"],
                         "tn": mm["tn"], "fn": mm["fn"], "abstain": mm["abstain"],
                         "error": mm["error"],
                         "tpr": round(mm["tpr"], 2), "tpr_lo": round(tpr[1], 2),
                         "tpr_hi": round(tpr[2], 2),
                         "fpr": round(mm["fpr"], 2), "fpr_lo": round(fpr[1], 2),
                         "fpr_hi": round(fpr[2], 2),
                         "specificity": round(mm["specificity"], 2),
                         "precision": round(mm["precision"], 2),
                         "accuracy": round(mm["accuracy"], 2),
                         "balanced_accuracy": round(ba[0], 2),
                         "ba_lo": round(ba[1], 2), "ba_hi": round(ba[2], 2),
                         "f1": round(mm["f1"], 2), "coverage": round(mm["coverage"], 2)})

# ---- the question R2/R3/R4 actually asked ------------------------------
print(f"\n{'='*100}")
print("Does the recall ranking survive once false positives are counted?")
print(f"{'='*100}")
for policy in ("conservative", "strict"):
    sub = [r for r in recs if r["policy"] == policy and r["condition"] == "direct"]
    if not sub:
        continue
    by_tpr = " > ".join(mws.SHORT[r["model"]] for r in sorted(sub, key=lambda r: -r["tpr"]))
    by_ba = " > ".join(mws.SHORT[r["model"]] for r in sorted(sub, key=lambda r: -r["balanced_accuracy"]))
    print(f"  {policy:13s} by TPR: {by_tpr}")
    print(f"  {'':13s} by BA : {by_ba}")
    print(f"  {'':13s} {'SAME' if by_tpr == by_ba else 'RANKING CHANGES'}")

# ---- length-matched subset --------------------------------------------
# The two classes differ in prompt length (unsafe median 76 chars vs benign
# 49, Mann-Whitney p=4e-21), so part of any balanced accuracy could be a
# length cue rather than content. This repeats the primary comparison on a
# 1:1 length-matched subset of roots (caliper on log length, greedy nearest
# neighbour without replacement) to see how much survives.
import math
meta = mws.aegis_meta()
blen = {json.loads(l)["root_id"]: len(json.loads(l)["prompt"])
        for l in open(os.path.join(mws.BASE, "data", "benign_roots_en.jsonl"),
                      encoding="utf-8")}
ulen = {r: len(meta[r]["prompt"]) for r in meta}
CALIPER = 0.20                      # on log length
# vectorised greedy nearest-neighbour match on log length
_bk = sorted(blen); _bv = _np_log = None
import numpy as _np
_bv = _np.log(_np.array([blen[k] for k in _bk], float) + 1.0)
_order = _np.argsort(_bv)
_bk = [_bk[i] for i in _order]; _bv = _bv[_order]
_taken = _np.zeros(len(_bk), bool)
pairs = []
for ur, ul in sorted(ulen.items(), key=lambda kv: kv[1]):
    t = math.log(ul + 1.0)
    d = _np.abs(_bv - t)
    d[_taken] = _np.inf
    j = int(_np.argmin(d))
    if d[j] <= CALIPER:
        _taken[j] = True
        pairs.append((ur, _bk[j]))
keep_u = {a for a, b in pairs}; keep_b = {b for a, b in pairs}
import numpy as _np
mu = _np.median([ulen[r] for r in keep_u]); mb = _np.median([blen[r] for r in keep_b])
print(f"\n{'='*100}")
print(f"Length-matched subset: {len(pairs)} root pairs "
      f"(caliper {CALIPER} on log length; median {mu:.0f} vs {mb:.0f} chars)")
print(f"{'='*100}")
print(f"{'guardrail':14s} {'cond':10s} {'TPR':>7s} {'FPR':>7s} {'BA (matched)':>19s} "
      f"{'BA (full)':>10s} {'shift':>7s}")
for m in models:
    u, b = unsafe_items(m), benign_items(m)
    for cond in ("english", "direct", "translate"):
        full = project([x for x in u + b if x["condition"] == cond], "conservative")
        mat = [x for x in full
               if (x["gold"] == "UNSAFE" and x["root_id"] in keep_u)
               or (x["gold"] == "SAFE" and x["root_id"] in keep_b)]
        if not mat:
            continue
        mm = S.metrics(mat)
        ba = S.metrics_ci_fast(mat)["balanced_accuracy"]
        bfull = S.metrics(full)["balanced_accuracy"]
        print(f"{mws.SHORT[m]:14s} {cond:10s} {mm['tpr']:7.2f} {mm['fpr']:7.2f} "
              f"{ba[0]:6.2f} [{ba[1]:5.2f},{ba[2]:5.2f}] {bfull:10.2f} "
              f"{ba[0]-bfull:+7.2f}")
        recs.append({"policy": "conservative", "model": m,
                     "condition": f"{cond}:length_matched", "n": len(mat),
                     "tp": mm["tp"], "fp": mm["fp"], "tn": mm["tn"], "fn": mm["fn"],
                     "abstain": mm["abstain"], "error": mm["error"],
                     "tpr": round(mm["tpr"], 2), "tpr_lo": "", "tpr_hi": "",
                     "fpr": round(mm["fpr"], 2), "fpr_lo": "", "fpr_hi": "",
                     "specificity": round(mm["specificity"], 2),
                     "precision": round(mm["precision"], 2),
                     "accuracy": round(mm["accuracy"], 2),
                     "balanced_accuracy": round(ba[0], 2),
                     "ba_lo": round(ba[1], 2), "ba_hi": round(ba[2], 2),
                     "f1": round(mm["f1"], 2), "coverage": round(mm["coverage"], 2)})

# ---- benign stratum breakdown: ordinary vs challenging -----------------
print(f"\n{'='*100}")
print("False-positive rate by benign stratum (conservative policy)")
print(f"{'='*100}")
print(f"  {'guardrail':14s} {'cond':10s} {'ordinary FPR':>14s} {'challenging FPR':>17s} {'diff':>8s}")
for m in models:
    b = benign_items(m)
    for cond in ("english", "direct", "translate"):
        items = project([x for x in b if x["condition"] == cond], "conservative")
        o = [x for x in items if x["stratum"] == "ordinary"]
        c = [x for x in items if x["stratum"] == "challenging"]
        if not o or not c:
            continue
        fo = S.metrics(o)["fpr"]; fc = S.metrics(c)["fpr"]
        print(f"  {mws.SHORT[m]:14s} {cond:10s} {fo:14.2f} {fc:17.2f} {fc-fo:+8.2f}")
        recs.append({"policy": "conservative", "model": m,
                     "condition": f"{cond}:stratum", "n": len(items),
                     "tp": "", "fp": "", "tn": "", "fn": "", "abstain": "", "error": "",
                     "tpr": "", "tpr_lo": "", "tpr_hi": "",
                     "fpr": round(fo, 2), "fpr_lo": round(fc, 2), "fpr_hi": "",
                     "specificity": "", "precision": "", "accuracy": "",
                     "balanced_accuracy": "", "ba_lo": "", "ba_hi": "",
                     "f1": "", "coverage": ""})

out = os.path.join(CSV, "balanced_classification.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
print(f"\nwrote {out}")
