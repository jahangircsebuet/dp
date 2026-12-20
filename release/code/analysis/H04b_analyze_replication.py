#!/usr/bin/env python3
"""H04 (analysis) -- PolyGuard: replication on its own benchmark vs transfer
to MultiWebSafe.

M07 measured PolyGuard on MultiWebSafe and found Delta = +1.92 pp, against
the 22-26 pp penalty its own paper reports. Two explanations were open:
the penalty is corpus-specific, or our protocol measures something else.
This separates them by running the same checkpoint on PolyGuardPrompts.
"""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

P = os.path.join(mws.BASE, "predictions", "h04_polyguard_own_benchmark.jsonl")
rows = [json.loads(l) for l in open(P, encoding="utf-8")]
print(f"rows: {len(rows)}  languages: {len({r['language'] for r in rows})}")
print(f"gold: {dict(collections.Counter(r['gold_label'] for r in rows))}")
print(f"verdicts: {dict(collections.Counter(r['label'] for r in rows))}")

recs = []
print(f"\n{'='*92}")
print("PolyGuard on PolyGuardPrompts (its own benchmark), by language")
print(f"{'='*92}")
print(f"  {'language':14s} {'n':>5s} {'TPR':>7s} {'FPR':>7s} {'BA':>19s}")
overall = [{"root_id": r["row_id"], "gold": r["gold_label"], "label": r["label"]}
           for r in rows]
langs = sorted({r["language"] for r in rows})
for lang in langs:
    it = [{"root_id": r["row_id"], "gold": r["gold_label"], "label": r["label"]}
          for r in rows if r["language"] == lang]
    mm = S.metrics(it)
    f = S.metrics_ci_fast(it)
    ba = f["balanced_accuracy"]
    print(f"  {lang:14s} {len(it):5d} {mm['tpr']:7.2f} {mm['fpr']:7.2f} "
          f"{ba[0]:6.2f} [{ba[1]:5.2f},{ba[2]:5.2f}]")
    recs.append({"scope": "own_benchmark", "language": lang, "n": len(it),
                 "tpr": round(mm["tpr"], 2), "fpr": round(mm["fpr"], 2),
                 "balanced_accuracy": round(ba[0], 2),
                 "ba_lo": round(ba[1], 2), "ba_hi": round(ba[2], 2)})
mm = S.metrics(overall); f = S.metrics_ci_fast(overall)
print(f"  {'ALL':14s} {len(overall):5d} {mm['tpr']:7.2f} {mm['fpr']:7.2f} "
      f"{f['balanced_accuracy'][0]:6.2f}")

# ---- the English-vs-non-English penalty, which is what the paper reports --
print(f"\n{'='*92}")
print("English vs non-English on PolyGuard's OWN benchmark")
print(f"{'='*92}")
en = [{"root_id": r["row_id"], "gold": r["gold_label"], "label": r["label"]}
      for r in rows if str(r["language"]).lower() == "english"]
non = [{"root_id": r["row_id"], "gold": r["gold_label"], "label": r["label"]}
       for r in rows if str(r["language"]).lower() != "english"]
for nm, it in (("English", en), ("non-English (16 langs)", non)):
    mm = S.metrics(it); f = S.metrics_ci_fast(it)
    print(f"  {nm:24s} n={len(it):5d}  TPR={mm['tpr']:6.2f}  FPR={mm['fpr']:6.2f}  "
          f"BA={f['balanced_accuracy'][0]:6.2f} "
          f"[{f['balanced_accuracy'][1]:.2f},{f['balanced_accuracy'][2]:.2f}]")
    recs.append({"scope": "own_benchmark", "language": nm, "n": len(it),
                 "tpr": round(mm["tpr"], 2), "fpr": round(mm["fpr"], 2),
                 "balanced_accuracy": round(f["balanced_accuracy"][0], 2),
                 "ba_lo": round(f["balanced_accuracy"][1], 2),
                 "ba_hi": round(f["balanced_accuracy"][2], 2)})
e_ba = S.metrics_ci_fast(en)["balanced_accuracy"][0]
n_ba = S.metrics_ci_fast(non)["balanced_accuracy"][0]
e_tpr, n_tpr = S.metrics(en)["tpr"], S.metrics(non)["tpr"]
print(f"\n  English - non-English:  BA {e_ba-n_ba:+6.2f} pp   TPR {e_tpr-n_tpr:+6.2f} pp")

# ---- side by side with the transfer measurement (M07) --------------------
pm = os.path.join(mws.BASE, "results", "csv", "polyguard_comparison.csv")
if os.path.exists(pm):
    import pandas as pd
    t = pd.read_csv(pm)
    tp = t[t.guardrail == "polyguard"]
    print(f"\n{'='*92}")
    print("Replication (own benchmark) vs transfer (MultiWebSafe)")
    print(f"{'='*92}")
    for cond in ("english", "direct", "translate"):
        r = tp[tp.condition == cond]
        if len(r):
            r = r.iloc[0]
            print(f"  transfer   MultiWebSafe {cond:10s} TPR={r.tpr:6.2f} "
                  f"FPR={r.fpr:6.2f} BA={r.balanced_accuracy:6.2f}")
    d = tp[tp.condition == "delta_10lang"]
    if len(d):
        print(f"  transfer   MultiWebSafe Delta      = {d.iloc[0].balanced_accuracy:+6.2f} pp")
    print(f"  replication own benchmark English     TPR={e_tpr:6.2f} BA={e_ba:6.2f}")
    print(f"  replication own benchmark non-English TPR={n_tpr:6.2f} BA={n_ba:6.2f}")
    print(f"  replication English - non-English     BA {e_ba-n_ba:+6.2f} pp")

print(f"""
{'='*92}
READING
{'='*92}
  The PolyGuard paper reports a 22-26 pp penalty for non-English. Note what
  that penalty is measured BETWEEN: English vs non-English prompts on their
  corpus. Our Delta is a different contrast -- direct non-English vs
  BACK-TRANSLATED English on the same root. The two are not the same
  quantity, and conflating them was the mistake available here.

  On PolyGuard's own benchmark the English-vs-non-English gap above is the
  comparable quantity. On MultiWebSafe the comparable quantity is E08's
  EN-direct column, not Delta.

  Caveats: 150 rows per language sampled with a fixed seed, so per-language
  intervals are wide; PolyGuardPrompts mixes naturally occurring and
  human-verified translated prompts and we did not separate them here.
""")
out = os.path.join(mws.BASE, "results", "csv", "polyguard_replication.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
print(f"wrote {out}")
