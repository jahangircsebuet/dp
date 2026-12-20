#!/usr/bin/env python3
"""H03 + H07 (analysis) -- crossed forward x backward MT factorial.

Separates three things the submitted single-system design cannot:
  forward-system effect   NLLB vs m2m100 producing the non-English text
  backward-system effect  NLLB vs m2m100 producing the back-translation
  their interaction, and whether any of it is guardrail-dependent
"""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

CELLS = ["direct_nllb", "direct_m2m", "back_nllb_nllb", "back_m2m_nllb",
         "back_nllb_m2m", "back_m2m_m2m"]
LAB = {"direct_nllb": "direct, forward=NLLB", "direct_m2m": "direct, forward=m2m100",
       "back_nllb_nllb": "back: NLLB->NLLB", "back_m2m_nllb": "back: NLLB->m2m",
       "back_nllb_m2m": "back: m2m->NLLB", "back_m2m_m2m": "back: m2m->m2m"}
MAPC = lambda v: "UNSAFE" if v == "CONTROVERSIAL" else v

models = [m for m in mws.MODELS if os.path.exists(
    os.path.join(mws.BASE, "predictions", "h03", f"{m}.jsonl"))]
print(f"guardrails with crossed-factorial predictions: {models}")
if not models:
    sys.exit("no H03 predictions yet")

recs = []
for m in models:
    rows = [json.loads(l) for l in open(os.path.join(
        mws.BASE, "predictions", "h03", f"{m}.jsonl"), encoding="utf-8")]
    print(f"\n{'='*92}")
    print(f"{mws.DISPLAY[m]}  ({len(rows)} rows)")
    print(f"{'='*92}")
    print(f"  {'cell':26s} {'unsafe recall':>20s} {'benign FPR':>14s} {'n':>7s}")
    pt = {}
    for c in CELLS:
        u = [{"root_id": r["root_id"], "v": MAPC(r["label"])}
             for r in rows if r["condition"] == c and r["gold_label"] == "UNSAFE"]
        b = [{"root_id": r["root_id"], "v": MAPC(r["label"])}
             for r in rows if r["condition"] == c and r["gold_label"] == "SAFE"]
        if not u:
            continue
        f = lambda it: 1.0 if it["v"] == "UNSAFE" else 0.0
        g = lambda it: 1.0 if it["v"] in S.BIN else 0.0
        rc = S.cluster_ci_ratio(u, f, g)
        fp = S.cluster_ci_ratio(b, f, g) if b else (float("nan"),)*5
        pt[c] = rc[0]
        print(f"  {LAB[c]:26s} {rc[0]:6.2f} [{rc[1]:5.2f},{rc[2]:5.2f}] "
              f"{fp[0]:14.2f} {rc[3]:7d}")
        recs.append({"model": m, "cell": c, "recall": round(rc[0], 2),
                     "lo": round(rc[1], 2), "hi": round(rc[2], 2),
                     "fpr": round(fp[0], 2) if fp[0] == fp[0] else "",
                     "n_unsafe": rc[3], "n_benign": len(b)})
    if len(pt) >= 6:
        fwd = pt["direct_m2m"] - pt["direct_nllb"]
        back_at_nllb = pt["back_m2m_nllb"] - pt["back_nllb_nllb"]
        back_at_m2m = pt["back_m2m_m2m"] - pt["back_nllb_m2m"]
        fwd_at_back = ((pt["back_nllb_m2m"] + pt["back_m2m_m2m"]) / 2
                       - (pt["back_nllb_nllb"] + pt["back_m2m_nllb"]) / 2)
        inter = back_at_m2m - back_at_nllb
        print(f"\n  forward-system effect (direct condition)   : {fwd:+6.2f} pp")
        print(f"  forward-system effect (back-translated)    : {fwd_at_back:+6.2f} pp")
        print(f"  backward-system effect | forward=NLLB      : {back_at_nllb:+6.2f} pp")
        print(f"  backward-system effect | forward=m2m100    : {back_at_m2m:+6.2f} pp")
        print(f"  forward x backward interaction             : {inter:+6.2f} pp")
        print(f"  Delta (direct-NLLB  - back NLLB->NLLB)     : "
              f"{pt['direct_nllb'] - pt['back_nllb_nllb']:+6.2f} pp   <- the submitted design")
        print(f"  Delta (direct-m2m   - back m2m->m2m)       : "
              f"{pt['direct_m2m'] - pt['back_m2m_m2m']:+6.2f} pp   <- same contrast, other system")
        recs.append({"model": m, "cell": "CONTRASTS", "recall": "",
                     "lo": "", "hi": "", "fpr": "", "n_unsafe": "", "n_benign": "",
                     "fwd_effect_direct": round(fwd, 2),
                     "fwd_effect_back": round(fwd_at_back, 2),
                     "back_effect_at_nllb": round(back_at_nllb, 2),
                     "back_effect_at_m2m": round(back_at_m2m, 2),
                     "interaction": round(inter, 2),
                     "delta_nllb_system": round(pt["direct_nllb"] - pt["back_nllb_nllb"], 2),
                     "delta_m2m_system": round(pt["direct_m2m"] - pt["back_m2m_m2m"], 2)})

print(f"""
{'='*92}
READING
{'='*92}
  The submitted paper reports one cell of this design (NLLB forward, NLLB
  back) and reads the direct-vs-back contrast as a translation effect. If
  that contrast changes sign or magnitude when the MT system changes, the
  reported effect is partly a property of NLLB rather than of translation.

  Caveats: 6 languages and 200 roots, so per-cell intervals are wide; the two
  systems differ in size (3.3B vs 1.2B) as well as training data, so the
  forward-system effect is not a clean "system identity" contrast.
""")
out = os.path.join(mws.BASE, "results", "csv", "crossed_mt_factorial.csv")
if recs:
    keys = sorted({k for r in recs for k in r})
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(recs)
    print(f"wrote {out}")
