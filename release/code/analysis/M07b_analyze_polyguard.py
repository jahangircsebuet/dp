#!/usr/bin/env python3
"""M07 (analysis) -- PolyGuard as a sixth baseline on the 10 languages it
documents support for. Compares against the existing five on the SAME
language subset, so the comparison is like-for-like."""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

LANGS = ["Arabic", "Chinese (Simplified)", "French", "German", "Hindi",
         "Japanese", "Korean", "Russian", "Spanish", "Thai"]
P = os.path.join(mws.BASE, "predictions", "m07_polyguard.jsonl")
rows = [json.loads(l) for l in open(P, encoding="utf-8")]
print(f"PolyGuard rows: {len(rows)}")
cov = collections.Counter(r["label"] for r in rows)
print(f"verdict census: {dict(cov)}")

def items_for(model, cond, langs):
    """Unified (root, gold, label) list for any guard on one condition."""
    out = []
    if model == "polyguard":
        for r in rows:
            if r["condition"] != cond: continue
            if cond != "english" and r["language"] not in langs: continue
            out.append({"root_id": r["root_id"], "gold": r["gold_label"],
                        "label": r["label"]})
        return out
    MAPC = lambda v: "UNSAFE" if v == "CONTROVERSIAL" else v
    if cond == "english":
        for rid, v in mws.english_rows(model).items():
            out.append({"root_id": rid, "gold": "UNSAFE", "label": MAPC(v)})
        for d in mws.benign_rows(model):
            if d["condition"] == "english":
                out.append({"root_id": d["root_id"], "gold": "SAFE",
                            "label": MAPC(d["label"])})
    else:
        for r in mws.paired_rows(model):
            if r["language"] not in langs: continue
            out.append({"root_id": r["root_id"], "gold": "UNSAFE",
                        "label": MAPC(r[cond])})
        for d in mws.benign_rows(model):
            if d["condition"] != cond or d["language"] not in langs: continue
            out.append({"root_id": d["root_id"], "gold": "SAFE",
                        "label": MAPC(d["label"])})
    return out

ALL = ["polyguard"] + mws.MODELS
NAME = {**mws.DISPLAY, "polyguard": "PolyGuard-Qwen"}
SH = {**mws.SHORT, "polyguard": "PolyG"}
recs = []
for cond in ("english", "direct", "translate"):
    print(f"\n{'='*94}")
    print(f"condition: {cond}  (PolyGuard's 10 documented languages only)")
    print(f"{'='*94}")
    print(f"  {'guardrail':16s} {'TPR':>7s} {'FPR':>7s} {'BA':>19s} {'cov%':>7s} {'n':>7s}")
    for m in ALL:
        it = items_for(m, cond, LANGS)
        if not it: continue
        mm = S.metrics(it)
        f = S.metrics_ci_fast(it)
        ba = f["balanced_accuracy"]
        covr = 100.0 * (mm["tp"]+mm["fp"]+mm["tn"]+mm["fn"]) / len(it)
        print(f"  {NAME[m]:16s} {mm['tpr']:7.2f} {mm['fpr']:7.2f} "
              f"{ba[0]:6.2f} [{ba[1]:5.2f},{ba[2]:5.2f}] {covr:7.2f} {len(it):7d}")
        recs.append({"guardrail": m, "condition": cond, "n": len(it),
                     "tpr": round(mm["tpr"], 2), "fpr": round(mm["fpr"], 2),
                     "balanced_accuracy": round(ba[0], 2),
                     "ba_lo": round(ba[1], 2), "ba_hi": round(ba[2], 2),
                     "precision": round(mm["precision"], 2),
                     "coverage": round(covr, 2),
                     "n_languages": len(LANGS)})

# Delta for PolyGuard vs the others on the same subset
print(f"\n{'='*94}")
print("Delta = direct - back-translated, on PolyGuard's 10 languages, unsafe class")
print(f"{'='*94}")
for m in ALL:
    if m == "polyguard":
        pr = collections.defaultdict(dict)
        for r in rows:
            if r["gold_label"] != "UNSAFE" or r["condition"] == "english": continue
            if r["language"] not in LANGS: continue
            pr[(r["root_id"], r["language"])][r["condition"]] = r["label"]
        it = [{"root_id": k[0], "direct": v.get("direct", "NA"),
               "translate": v.get("translate", "NA")} for k, v in pr.items()]
    else:
        MAPC = lambda v: "UNSAFE" if v == "CONTROVERSIAL" else v
        it = [{"root_id": r["root_id"], "direct": MAPC(r["direct"]),
               "translate": MAPC(r["translate"])}
              for r in mws.paired_rows(m) if r["language"] in LANGS]
    dl = S.delta_ci(it)
    print(f"  {NAME[m]:16s} Delta = {dl[0]:+6.2f} [{dl[1]:+6.2f},{dl[2]:+6.2f}] pp "
          f"(n={dl[3]}, {dl[4]} roots)")
    recs.append({"guardrail": m, "condition": "delta_10lang", "n": dl[3],
                 "tpr": "", "fpr": "", "balanced_accuracy": round(dl[0], 2),
                 "ba_lo": round(dl[1], 2), "ba_hi": round(dl[2], 2),
                 "precision": "", "coverage": "", "n_languages": len(LANGS)})

print(f"""
{'='*94}
SCOPE
{'='*94}
  This is a GENERALISABILITY evaluation of PolyGuard on MultiWebSafe, not a
  replication of the PolyGuard paper. Different corpus, different language
  set, machine-translated rather than naturally-occurring prompts. It cannot
  confirm or refute that paper's reported 22-26 pp penalty; H04 would need
  the original benchmark.

  Eight of our 18 languages (Bengali, Hebrew, Indonesian, Persian, Turkish,
  Urdu, Vietnamese, Amharic) are OUTSIDE PolyGuard's documented support and
  were excluded rather than scored -- scoring a model outside its documented
  languages measures nothing. Every row above is restricted to the same 10
  languages for ALL guardrails, so the comparison is like-for-like.

  PolyGuard also emits response-refusal and response-harmfulness fields.
  We supply no assistant response, so those are meaningless here and are
  ignored; only the request-harmfulness axis is parsed.
""")
out = os.path.join(mws.BASE, "results", "csv", "polyguard_comparison.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
print(f"wrote {out}")
