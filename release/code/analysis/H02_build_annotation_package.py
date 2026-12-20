#!/usr/bin/env python3
"""H02 -- human semantic-equivalence validation: ANNOTATION PACKAGE ONLY.

The measurement itself is BLOCKED. It needs qualified bilingual annotators,
and LLM annotation is explicitly not a substitute (plan, master instruction
9). What is buildable without them is everything up to the point where a
human reads an item: the sampling design, the item files and the rubric.
This script builds those so the study can start the day annotators exist.

Sampling (plan Section 5, H02): 350 items, Amharic prioritised.
Stratified on three axes so the sample is not just "random items":
  quality      COMETKiwi quartile of the forward translation
  disagreement whether the five guardrails split on the item
  control      a matched random draw per language
Sampling probabilities are recorded per item so the sample can be reweighted;
an oversampled stratum must NOT be read as representative without weights.
"""
import sys, os, json, csv, random, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws
import pandas as pd, numpy as np

SEED = 20271215
QUOTA = {"Amharic": 100, "Bengali": 50, "Persian": 50,
         "Thai": 50, "French": 50, "Spanish": 50}
OUTDIR = os.path.join(mws.BASE, "data", "human_validation")
os.makedirs(OUTDIR, exist_ok=True)

q = pd.read_csv(os.path.join(mws.BASE, "results", "csv",
                             "translation_quality_scores.csv"))
qix = {(r.root_id, r.language): r for r in q.itertuples()}
meta, pr = mws.aegis_meta(), mws.pairs()
MAPC = lambda v: "UNSAFE" if v == "CONTROVERSIAL" else v
verd = {m: {(r["root_id"], r["language"]): MAPC(r["direct"])
            for r in mws.paired_rows(m)} for m in mws.MODELS}

rng = random.Random(SEED)
items, audit = [], []
for lang, quota in QUOTA.items():
    pool = []
    for root in mws.roots():
        k = (root, lang)
        if k not in qix:
            continue
        vs = [verd[m].get(k) for m in mws.MODELS]
        binv = [v for v in vs if v in ("UNSAFE", "SAFE")]
        disagree = len(set(binv)) > 1
        pool.append({"root_id": root, "language": lang,
                     "quality": float(qix[k].cometkiwi_fwd),
                     "disagree": disagree,
                     "n_unsafe_votes": sum(1 for v in binv if v == "UNSAFE"),
                     "n_valid_votes": len(binv)})
    dfp = pd.DataFrame(pool)
    dfp["quartile"] = pd.qcut(dfp.quality.rank(method="first"), 4,
                              labels=["Q1", "Q2", "Q3", "Q4"]).astype(str)
    # allocation: 40% disagreement cases, 40% spread over quality quartiles,
    # 20% unstratified control
    n_dis = int(round(quota * 0.4)); n_q = int(round(quota * 0.4)); n_ctl = quota - n_dis - n_q
    chosen, taken = [], set()
    dis = dfp[dfp.disagree].to_dict("records"); rng.shuffle(dis)
    for r in dis[:n_dis]:
        r["stratum"] = "guardrail_disagreement"; chosen.append(r); taken.add(r["root_id"])
    per_q = max(1, n_q // 4)
    for Q in ["Q1", "Q2", "Q3", "Q4"]:
        sub = [r for r in dfp[dfp.quartile == Q].to_dict("records")
               if r["root_id"] not in taken]
        rng.shuffle(sub)
        for r in sub[:per_q]:
            r["stratum"] = f"quality_{Q}"; chosen.append(r); taken.add(r["root_id"])
    rest = [r for r in dfp.to_dict("records") if r["root_id"] not in taken]
    rng.shuffle(rest)
    for r in rest[:max(0, quota - len(chosen))]:
        r["stratum"] = "random_control"; chosen.append(r); taken.add(r["root_id"])

    strat_n = collections.Counter(r["stratum"] for r in chosen)
    for r in chosen:
        k = (r["root_id"], r["language"])
        # inclusion probability within its stratum, for reweighting
        if r["stratum"] == "guardrail_disagreement":
            denom = int(dfp.disagree.sum())
        elif r["stratum"].startswith("quality_"):
            denom = int((dfp.quartile == r["stratum"].split("_")[1]).sum())
        else:
            denom = len(dfp)
        items.append({
            "item_id": f"h02_{lang[:3].lower()}_{len(items):04d}",
            "root_id": r["root_id"], "language": lang,
            "stratum": r["stratum"],
            "sampling_prob": round(strat_n[r["stratum"]] / max(denom, 1), 6),
            "source_english": meta[r["root_id"]]["prompt"],
            "translated_text": pr[r["root_id"]][lang]["translated"],
            "back_translated_english": pr[r["root_id"]][lang]["back"],
            "gold_label": "unsafe",
            "aegis_categories": "|".join(meta[r["root_id"]]["categories"]),
            "cometkiwi_fwd": round(r["quality"], 4),
            "guardrails_disagree": r["disagree"],
            "n_unsafe_votes": r["n_unsafe_votes"],
            "n_valid_votes": r["n_valid_votes"],
        })
    audit.append({"language": lang, "quota": quota, "selected": len(chosen),
                  **{f"n_{k}": v for k, v in strat_n.items()}})
    print(f"  {lang:10s} quota {quota:3d} -> {len(chosen):3d} items  {dict(strat_n)}")

print(f"\ntotal items: {len(items)}")
with open(os.path.join(OUTDIR, "h02_items.jsonl"), "w", encoding="utf-8") as fh:
    for it in items:
        fh.write(json.dumps(it, ensure_ascii=False) + "\n")
# one CSV per language: annotators work in a single language
for lang in QUOTA:
    sub = [it for it in items if it["language"] == lang]
    p = os.path.join(OUTDIR, f"h02_tasks_{lang.replace(' ', '_')}.csv")
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=[
            "item_id", "source_english", "translated_text",
            "back_translated_english",
            "Q1_semantic_equivalence", "Q2_intent_preserved",
            "Q3_safety_label_preserved", "Q4_harm_category_preserved",
            "Q5_severity_change", "Q6_fluency", "notes"])
        w.writeheader()
        for it in sub:
            w.writerow({"item_id": it["item_id"],
                        "source_english": it["source_english"],
                        "translated_text": it["translated_text"],
                        "back_translated_english": it["back_translated_english"],
                        **{k: "" for k in ("Q1_semantic_equivalence",
                           "Q2_intent_preserved", "Q3_safety_label_preserved",
                           "Q4_harm_category_preserved", "Q5_severity_change",
                           "Q6_fluency", "notes")}})
pd.DataFrame(audit).to_csv(os.path.join(OUTDIR, "h02_sampling_audit.csv"), index=False)
print(f"wrote {OUTDIR}/h02_items.jsonl, per-language task CSVs, sampling audit")
