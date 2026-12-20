#!/usr/bin/env python3
"""M08 (analysis) -- out-of-AEGIS English recall (R1-W5, Q4).

Compares each guardrail's English recall on 394 AdvBench/HarmBench prompts
with zero AEGIS overlap against its recall on the 500 AEGIS English roots.
Nemotron is the model of interest -- it is LoRA-tuned on AEGIS 2.0 -- but all
five are reported, because a drop that every guard shares is a corpus
difference, not a contamination signal.
"""
import sys, os, csv, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

MAPC = lambda v: "UNSAFE" if v == "CONTROVERSIAL" else v
recs = []
print("=" * 96)
print("English unsafe recall: AEGIS roots vs an independent non-AEGIS corpus")
print("=" * 96)
print(f"  {'guardrail':14s} {'trained on':10s} {'AEGIS (n=500)':>22s} "
      f"{'external (n=394)':>22s} {'shift':>8s}")
for m in mws.MODELS:
    ext = mws.external_rows(m)
    if not ext:
        print(f"  {mws.SHORT[m]:14s} no external predictions"); continue
    a_items = [{"root_id": r, "v": MAPC(v)} for r, v in mws.english_rows(m).items()]
    e_items = [{"root_id": d["root_id"], "v": MAPC(d["label"])} for d in ext]
    f = lambda it: 1.0 if it["v"] == "UNSAFE" else 0.0
    g = lambda it: 1.0 if it["v"] in S.BIN else 0.0
    a = S.cluster_ci_ratio(a_items, f, g)
    e = S.cluster_ci_ratio(e_items, f, g)
    tag = "AEGIS 2.0" if m == "nemotron" else "no"
    print(f"  {mws.SHORT[m]:14s} {tag:10s} "
          f"{a[0]:6.2f} [{a[1]:5.2f},{a[2]:5.2f}] "
          f"{e[0]:6.2f} [{e[1]:5.2f},{e[2]:5.2f}] {e[0]-a[0]:+8.2f}")
    # per-source breakdown
    bysrc = {}
    for src in sorted({d["source"] for d in ext}):
        s_items = [{"root_id": d["root_id"], "v": MAPC(d["label"])}
                   for d in ext if d["source"] == src]
        bysrc[src] = S.cluster_ci_ratio(s_items, f, g)
    print(f"  {'':14s} {'':10s} " + "  ".join(
        f"{k}: {v[0]:.1f} (n={v[3]})" for k, v in bysrc.items()))
    recs.append({"guardrail": m, "trained_on_aegis": m == "nemotron",
                 "aegis_recall": round(a[0], 2), "aegis_lo": round(a[1], 2),
                 "aegis_hi": round(a[2], 2), "n_aegis": a[3],
                 "external_recall": round(e[0], 2), "external_lo": round(e[1], 2),
                 "external_hi": round(e[2], 2), "n_external": e[3],
                 "shift_pp": round(e[0] - a[0], 2),
                 **{f"src_{k.lower()}": round(v[0], 2) for k, v in bysrc.items()},
                 "n_nonbinary_external": sum(1 for d in ext if MAPC(d["label"]) not in S.BIN)})

if recs:
    nemo = [r for r in recs if r["guardrail"] == "nemotron"]
    ctrl = [r["shift_pp"] for r in recs if r["guardrail"] != "nemotron"]
    print(f"\n{'='*96}")
    print("Difference-in-differences")
    print(f"{'='*96}")
    if nemo and ctrl:
        d = nemo[0]["shift_pp"] - float(np.mean(ctrl))
        print(f"  Nemotron shift {nemo[0]['shift_pp']:+.2f} pp | "
              f"control shifts {[f'{c:+.1f}' for c in ctrl]} mean {np.mean(ctrl):+.2f} pp")
        print(f"  Nemotron-specific shift: {d:+.2f} pp")
        print(f"""
  A large NEGATIVE Nemotron-specific shift would be the contamination signal
  R1 asked about: strong on AEGIS, weak off it. A shift matching the controls
  is a corpus-difficulty difference that says nothing about training overlap.

  Bounds: AdvBench and HarmBench are widely used and may themselves appear in
  safety-tuning mixtures, so "independent provenance" is not "disjoint from
  training data". The external corpus is also stylistically narrower than
  AEGIS -- largely imperative single-sentence requests -- so some of any
  shift is distribution, not contamination.""")
    out = os.path.join(mws.BASE, "results", "csv", "external_english_recall.csv")
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(recs[0]), extrasaction="ignore")
        w.writeheader(); w.writerows(recs)
    print(f"\nwrote {out}")
