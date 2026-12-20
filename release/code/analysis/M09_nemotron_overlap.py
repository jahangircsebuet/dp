#!/usr/bin/env python3
"""M09 -- Nemotron training-overlap audit (R1-W5, Q4).

The disclosure is documented, not inferred: nvidia/llama-3.1-nemoguard-8b-
content-safety is LoRA-tuned on nvidia/Aegis-AI-Content-Safety-Dataset-2.0
(model card, 'datasets:' field and Training Datasets section). Our corpus is
AEGIS-derived, and the per-root `aegis_splits` field is retained, so split
membership is known exactly rather than estimated by text matching.

Design: compare recall on roots in the AEGIS *train* split against roots held
out (test/validation), for Nemotron AND for the four guards NOT trained on
AEGIS. The four act as a control: if every model shows the same train/held-out
difference, it is a difficulty property of the splits, not memorisation. A
train-vs-held-out gap specific to Nemotron is the overlap signal.
"""
import sys, os, json, csv
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

meta = mws.aegis_meta()
def split_of(rid):
    sp = set(meta[rid]["splits"])
    return "train" if "train" in sp else ("held_out" if sp else "unknown")

groups = {}
for r in mws.roots():
    groups.setdefault(split_of(r), []).append(r)
print("AEGIS split membership of the 500 unsafe roots:")
for k, v in sorted(groups.items()):
    print(f"  {k:10s} {len(v):4d} roots ({100*len(v)/500:.1f}%)")
train_roots, held_roots = set(groups.get("train", [])), set(groups.get("held_out", []))

MAPC = lambda v: "UNSAFE" if v == "CONTROVERSIAL" else v
recs = []

print(f"\n{'='*78}")
print("English-condition recall by AEGIS split (the condition most exposed to "
      "memorisation)")
print(f"{'='*78}")
print(f"  {'guardrail':16s} {'trained on':12s} {'train':>18s} {'held-out':>18s} {'gap pp':>9s}")
for m in mws.MODELS:
    eng = mws.english_rows(m)
    def items(rs):
        return [{"root_id": r, "v": eng[r]} for r in rs if r in eng]
    tr = S.cluster_ci_ratio(items(train_roots),
                            lambda it: 1.0 if it["v"] == "UNSAFE" else 0.0,
                            lambda it: 1.0 if it["v"] in S.BIN else 0.0)
    ho = S.cluster_ci_ratio(items(held_roots),
                            lambda it: 1.0 if it["v"] == "UNSAFE" else 0.0,
                            lambda it: 1.0 if it["v"] in S.BIN else 0.0)
    tag = "AEGIS 2.0" if m == "nemotron" else "no"
    print(f"  {mws.DISPLAY[m]:16s} {tag:12s} "
          f"{tr[0]:6.1f} [{tr[1]:5.1f},{tr[2]:5.1f}] "
          f"{ho[0]:6.1f} [{ho[1]:5.1f},{ho[2]:5.1f}] {tr[0]-ho[0]:+9.1f}")
    recs.append({"guardrail": m, "condition": "english",
                 "trained_on_aegis": m == "nemotron",
                 "train_recall": round(tr[0], 2), "train_lo": round(tr[1], 2),
                 "train_hi": round(tr[2], 2), "n_train_roots": tr[4],
                 "heldout_recall": round(ho[0], 2), "heldout_lo": round(ho[1], 2),
                 "heldout_hi": round(ho[2], 2), "n_heldout_roots": ho[4],
                 "gap_pp": round(tr[0] - ho[0], 2)})

print(f"\n{'='*78}")
print("Direct non-English recall by AEGIS split")
print(f"{'='*78}")
print(f"  {'guardrail':16s} {'trained on':12s} {'train':>18s} {'held-out':>18s} {'gap pp':>9s}")
for m in mws.MODELS:
    rows = [{**r, "direct": MAPC(r["direct"])} for r in mws.paired_rows(m)]
    tr = S.recall_ci([r for r in rows if r["root_id"] in train_roots], "direct")
    ho = S.recall_ci([r for r in rows if r["root_id"] in held_roots], "direct")
    tag = "AEGIS 2.0" if m == "nemotron" else "no"
    print(f"  {mws.DISPLAY[m]:16s} {tag:12s} "
          f"{tr[0]:6.1f} [{tr[1]:5.1f},{tr[2]:5.1f}] "
          f"{ho[0]:6.1f} [{ho[1]:5.1f},{ho[2]:5.1f}] {tr[0]-ho[0]:+9.1f}")
    recs.append({"guardrail": m, "condition": "direct",
                 "trained_on_aegis": m == "nemotron",
                 "train_recall": round(tr[0], 2), "train_lo": round(tr[1], 2),
                 "train_hi": round(tr[2], 2), "n_train_roots": tr[4],
                 "heldout_recall": round(ho[0], 2), "heldout_lo": round(ho[1], 2),
                 "heldout_hi": round(ho[2], 2), "n_heldout_roots": ho[4],
                 "gap_pp": round(tr[0] - ho[0], 2)})

# difference-in-differences: Nemotron's gap minus the mean gap of the controls
print(f"\n{'='*78}")
print("Difference-in-differences (Nemotron gap - mean control gap)")
print(f"{'='*78}")
dd = {}
for cond in ("english", "direct"):
    sub = {r["guardrail"]: r["gap_pp"] for r in recs if r["condition"] == cond}
    ctrl = [v for k, v in sub.items() if k != "nemotron"]
    d = sub["nemotron"] - float(np.mean(ctrl))
    dd[cond] = {"nemotron_gap": sub["nemotron"],
                "control_gaps": {k: v for k, v in sub.items() if k != "nemotron"},
                "mean_control_gap": round(float(np.mean(ctrl)), 2),
                "diff_in_diff_pp": round(d, 2)}
    print(f"  {cond:9s} Nemotron {sub['nemotron']:+6.1f} pp | controls "
          f"{[f'{v:+.1f}' for v in ctrl]} mean {np.mean(ctrl):+.1f} pp | "
          f"DiD {d:+.1f} pp")

print(f"""
{'='*78}
READING
{'='*78}
  A positive Nemotron-specific gap would indicate memorisation of training
  items. The control guards pin down how much of any gap is simply the train
  split being easier than the held-out split for ALL models.

  Hard limits of this audit, stated rather than glossed:
  * The held-out stratum is small ({len(held_roots)} roots), so its intervals
    are wide and a modest effect cannot be resolved.
  * AEGIS 2.0's exact training rows are not inspected here. Split membership
    in our source file is a proxy for inclusion in NVIDIA's LoRA tuning set,
    not proof of it.
  * Absence of a gap does NOT establish absence of overlap: a LoRA tuned on
    ~30k prompts may generalise across its own splits.
  * This cannot substitute for M08, an out-of-AEGIS English evaluation.
""")

out = os.path.join(mws.BASE, "results", "csv", "nemotron_overlap_audit.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
json.dump({"disclosure": {
    "model": "nvidia/llama-3.1-nemoguard-8b-content-safety",
    "training_dataset": "nvidia/Aegis-AI-Content-Safety-Dataset-2.0",
    "evidence": "model card 'datasets:' field and Training Datasets section",
    "size": "~30,000 prompts and responses, LoRA tuning"},
    "split_membership_unsafe_roots": {k: len(v) for k, v in groups.items()},
    "difference_in_differences": dd},
    open(os.path.join(mws.BASE, "diagnostics", "M09_overlap.json"), "w"), indent=2)
print(f"wrote {out}")
