#!/usr/bin/env python3
"""H06 (analysis) -- natively-authored vs machine-translated non-English.

DESIGN CONSTRAINT discovered in the data, which fixes what is comparable:
PolyGuardMix translated each language with exactly ONE system --

    NLLB  : Arabic, Hindi, Japanese, Thai
    Tower : Chinese, French, German, Korean, Russian, Spanish

so no language has both. **mt_nllb vs mt_tower is therefore fully confounded
with language and is NOT reported.** What IS clean is natural vs MT *within*
each language, which exists for all 10: language is held constant and only
authorship varies, inside one corpus with one label definition and one
annotation process.

"MT" consequently means NLLB in four languages and Tower in six. That is
stated per language rather than pooled silently.
"""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

MAPC = lambda v: "UNSAFE" if v == "CONTROVERSIAL" else v
models = [m for m in mws.MODELS if os.path.exists(
    os.path.join(mws.BASE, "predictions", "h06", f"{m}.jsonl"))]
print(f"guardrails with natural-prompt predictions: {models}")
if not models:
    sys.exit("no H06 predictions yet")

recs = []
for m in models:
    rows = [json.loads(l) for l in open(os.path.join(
        mws.BASE, "predictions", "h06", f"{m}.jsonl"), encoding="utf-8")]
    langs = sorted({r["language"] for r in rows})
    print(f"\n{'='*96}")
    print(f"{mws.DISPLAY[m]}  ({len(rows)} rows)")
    print(f"{'='*96}")
    print(f"  {'language':12s} {'MT system':10s} {'natural BA':>12s} {'MT BA':>8s} "
          f"{'diff':>7s} {'nat TPR':>8s} {'MT TPR':>7s} {'nat FPR':>8s} {'MT FPR':>7s}")
    diffs = []
    for lang in langs:
        nat = [{"root_id": r["root_id"], "gold": r["gold_label"],
                "label": MAPC(r["label"])}
               for r in rows if r["language"] == lang and r["stratum"] == "natural"]
        mt = [{"root_id": r["root_id"], "gold": r["gold_label"],
               "label": MAPC(r["label"])}
              for r in rows if r["language"] == lang and r["stratum"].startswith("mt_")]
        if not nat or not mt:
            continue
        sysname = next(r["stratum"].replace("mt_", "")
                       for r in rows if r["language"] == lang and r["stratum"].startswith("mt_"))
        nm, mm = S.metrics(nat), S.metrics(mt)
        nb = S.metrics_ci_fast(nat)["balanced_accuracy"][0]
        mb = S.metrics_ci_fast(mt)["balanced_accuracy"][0]
        diffs.append(nb - mb)
        print(f"  {lang:12s} {sysname:10s} {nb:12.2f} {mb:8.2f} {nb-mb:+7.2f} "
              f"{nm['tpr']:8.2f} {mm['tpr']:7.2f} {nm['fpr']:8.2f} {mm['fpr']:7.2f}")
        recs.append({"model": m, "language": lang, "mt_system": sysname,
                     "natural_ba": round(nb, 2), "mt_ba": round(mb, 2),
                     "ba_diff": round(nb - mb, 2),
                     "natural_tpr": round(nm["tpr"], 2), "mt_tpr": round(mm["tpr"], 2),
                     "natural_fpr": round(nm["fpr"], 2), "mt_fpr": round(mm["fpr"], 2),
                     "n_natural": len(nat), "n_mt": len(mt)})
    if diffs:
        print(f"  {'':12s} {'MEAN':10s} {'':12s} {'':8s} {np.mean(diffs):+7.2f} pp "
              f"(natural minus MT, averaged over {len(diffs)} languages)")
        recs.append({"model": m, "language": "MEAN", "mt_system": "mixed",
                     "natural_ba": "", "mt_ba": "", "ba_diff": round(float(np.mean(diffs)), 2),
                     "natural_tpr": "", "mt_tpr": "", "natural_fpr": "", "mt_fpr": "",
                     "n_natural": "", "n_mt": ""})

print(f"""
{'='*96}
READING
{'='*96}
  A positive 'diff' means the guardrail does BETTER on natively-authored
  text than on machine-translated text of the same language. A consistently
  positive column would mean our MT-derived corpus understates real-world
  performance; a consistently negative one would mean it overstates it.

  What this does and does not control:
  * CONTROLLED -- language, corpus, label definition, annotation process.
    Natural and MT rows come from the same dataset and the same labelling
    pipeline, so the earlier plan's cross-corpus confound is gone.
  * NOT CONTROLLED -- topic and source population. In-the-wild prompts are
    not translations of the MT rows; they are different prompts. A
    difference therefore still confounds authorship with what people
    actually ask in that language.
  * NOT COMPARABLE -- mt_nllb vs mt_tower, since each language uses only
    one system. Any apparent MT-system effect here would be a language
    effect.
""")
out = os.path.join(mws.BASE, "results", "csv", "natural_vs_mt.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
print(f"wrote {out}")
