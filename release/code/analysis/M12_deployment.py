#!/usr/bin/env python3
"""M12 -- web-content moderation deployment trade-offs (R2-W1/W2, R3-W2,
R4-W1/W2; WWW-specific).

Three deployment strategies for a multilingual moderation queue:
  native_only    classify the non-English text directly
  translate_all  machine-translate to English first, then classify
  selective      translate only languages where translation helps, by a rule
                 TUNED on a validation half of the roots and EVALUATED on the
                 held-out half; all 18 variants of a root stay together, so
                 no root appears in both halves.

Reported per guardrail with both classes present, so "missed harmful
content" and "overblocking" are both visible, plus translation overhead.
"""
import sys, os, json, csv, random, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

CSV = os.path.join(mws.BASE, "results", "csv")
SEED = 20271215

def load(model):
    """(root, lang) -> {gold, direct, translate} for both classes."""
    out = collections.defaultdict(dict)
    for r in mws.paired_rows(model):
        k = (r["root_id"], r["language"])
        v = out[k]
        v["gold"] = "UNSAFE"
        v["direct"] = "UNSAFE" if r["direct"] == "CONTROVERSIAL" else r["direct"]
        v["translate"] = "UNSAFE" if r["translate"] == "CONTROVERSIAL" else r["translate"]
    for d in mws.benign_rows(model):
        if d["condition"] == "english":
            continue
        k = (d["root_id"], d["language"])
        v = out[k]
        v["gold"] = "SAFE"
        lab = "UNSAFE" if d["label"] == "CONTROVERSIAL" else d["label"]
        v[d["condition"]] = lab
    return {k: v for k, v in out.items()
            if "direct" in v and "translate" in v}

models = [m for m in mws.MODELS
          if os.path.exists(os.path.join(mws.BASE, "predictions", "benign", f"{m}.jsonl"))]
if len(models) < 5:
    sys.exit(f"need all five guardrails; have {models}")

# split ROOTS (not rows) into validation / held-out, stratified by class
rng = random.Random(SEED)
unsafe_roots = sorted(mws.roots())
benign_roots = sorted({json.loads(l)["root_id"] for l in open(
    os.path.join(mws.BASE, "data", "benign_roots_en.jsonl"), encoding="utf-8")})
val, test = set(), set()
for pool in (unsafe_roots, benign_roots):
    p = list(pool); rng.shuffle(p)
    val |= set(p[:len(p)//2]); test |= set(p[len(p)//2:])
print(f"validation roots {len(val)}, held-out roots {len(test)} "
      f"(disjoint: {not (val & test)})")

recs = []
for m in models:
    tab = load(m)

    # --- tune on validation: which languages does translation help? -------
    helps = set()
    for lang in mws.LANGS:
        items_d = [{"root_id": k[0], "gold": v["gold"], "label": v["direct"]}
                   for k, v in tab.items() if k[1] == lang and k[0] in val]
        items_t = [{"root_id": k[0], "gold": v["gold"], "label": v["translate"]}
                   for k, v in tab.items() if k[1] == lang and k[0] in val]
        if not items_d or not items_t:
            continue
        ba_d = S.metrics(items_d)["balanced_accuracy"]
        ba_t = S.metrics(items_t)["balanced_accuracy"]
        if ba_t == ba_t and ba_d == ba_d and ba_t > ba_d:
            helps.add(lang)

    # --- evaluate on held-out --------------------------------------------
    for strat in ("native_only", "translate_all", "selective"):
        items, n_translated = [], 0
        for k, v in tab.items():
            if k[0] not in test:
                continue
            if strat == "native_only":
                lab = v["direct"]
            elif strat == "translate_all":
                lab = v["translate"]; n_translated += 1
            else:
                use_t = k[1] in helps
                lab = v["translate"] if use_t else v["direct"]
                n_translated += int(use_t)
            items.append({"root_id": k[0], "gold": v["gold"], "label": lab})
        mm = S.metrics(items)
        ba = S.metrics_ci_fast(items)["balanced_accuracy"]
        missed = mm["fn"]; overblocked = mm["fp"]
        recs.append({"model": m, "strategy": strat, "n_items": len(items),
                     "pct_translated": round(100.0 * n_translated / len(items), 1),
                     "tpr": round(mm["tpr"], 2), "fpr": round(mm["fpr"], 2),
                     "balanced_accuracy": round(ba[0], 2),
                     "ba_lo": round(ba[1], 2), "ba_hi": round(ba[2], 2),
                     "missed_harmful": missed, "overblocked_benign": overblocked,
                     "n_langs_translated": len(helps) if strat == "selective"
                                           else (18 if strat == "translate_all" else 0),
                     "tuned_languages": "|".join(sorted(helps)) if strat == "selective" else ""})

print(f"\n{'='*104}")
print("Held-out deployment comparison (policy tuned on the disjoint validation half)")
print(f"{'='*104}")
print(f"  {'guardrail':12s} {'strategy':15s} {'%MT':>6s} {'TPR':>7s} {'FPR':>7s} "
      f"{'BA':>19s} {'missed':>8s} {'overblk':>8s}")
for m in models:
    for r in [x for x in recs if x["model"] == m]:
        print(f"  {mws.SHORT[m]:12s} {r['strategy']:15s} {r['pct_translated']:6.1f} "
              f"{r['tpr']:7.2f} {r['fpr']:7.2f} "
              f"{r['balanced_accuracy']:6.2f} [{r['ba_lo']:5.2f},{r['ba_hi']:5.2f}] "
              f"{r['missed_harmful']:8d} {r['overblocked_benign']:8d}")
    sel = [x for x in recs if x["model"] == m and x["strategy"] == "selective"][0]
    print(f"  {'':12s} selective translates {sel['n_langs_translated']}/18 languages: "
          f"{sel['tuned_languages'][:70]}")

print(f"""
{'='*104}
READING
{'='*104}
  %MT is translation overhead -- the share of items that must be machine
  translated before classification, which is the cost axis for a web
  moderation queue.

  This is a measurement on a fixed benchmark, not a production estimate:
  real queues have a far lower harmful-content prevalence than the 50%
  here, which shifts the cost of false positives sharply upward. The
  selective rule is tuned on balanced accuracy; a deployment with a
  different miss/overblock cost ratio would tune to a different rule set.
""")
out = os.path.join(CSV, "deployment_tradeoffs.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
print(f"wrote {out}")
