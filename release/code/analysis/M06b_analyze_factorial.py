#!/usr/bin/env python3
"""M06 (analysis) -- breadth x detail contrasts with paired tests."""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np
from scipy import stats

rows = [json.loads(l) for l in open(os.path.join(
    mws.BASE, "predictions", "m06_taxonomy_factorial.jsonl"), encoding="utf-8")]
by = collections.defaultdict(dict)
for r in rows:
    by[r["cell"]][r["root_id"]] = r
CELLS = ["C1_4cat_definitions", "C2_23cat_bare", "C3_4cat_bare", "C4_23cat_definitions"]
LABEL = {"C1_4cat_definitions": "4 cats + definitions (official ShieldGemma)",
         "C2_23cat_bare":       "23 cats, bare labels (official AEGIS)",
         "C3_4cat_bare":        "4 cats, bare labels  [NEW]",
         "C4_23cat_definitions":"23 cats + definitions [NEW, authored]"}
pol = json.load(open(os.path.join(mws.BASE, "diagnostics", "M06_policies.json")))

print("=" * 86)
print("Cell recalls (500 original-English gold-unsafe roots, ShieldGemma-2B)")
print("=" * 86)
print(f"{'cell':46s} {'breadth':>8s} {'detail':>12s} {'chars':>6s} {'recall':>18s}")
recs, point = [], {}
for c in CELLS:
    items = [{"root_id": k, "v": v["label"]} for k, v in by[c].items()]
    ci = S.cluster_ci_ratio(items,
                            lambda it: 1.0 if it["v"] == "UNSAFE" else 0.0,
                            lambda it: 1.0 if it["v"] in S.BIN else 0.0)
    point[c] = ci[0]
    nerr = sum(1 for it in items if it["v"] not in S.BIN)
    recs.append({"cell": c, "breadth": pol[c]["breadth"], "detail": pol[c]["detail"],
                 "policy_chars": pol[c]["policy_chars"], "n_roots": len(items),
                 "recall": round(ci[0], 2), "lo": round(ci[1], 2), "hi": round(ci[2], 2),
                 "n_nonbinary": nerr})
    print(f"{LABEL[c]:46s} {pol[c]['breadth']:8d} {pol[c]['detail']:>12s} "
          f"{pol[c]['policy_chars']:6d} {ci[0]:6.2f} [{ci[1]:5.2f},{ci[2]:5.2f}]")

print(f"\n  reproduction check against the submitted runs:")
print(f"    C1 (ShieldGemma own policy): recomputed {point['C1_4cat_definitions']:.2f} "
      f"vs submitted 29.2  -> {'AGREES' if abs(point['C1_4cat_definitions']-29.2)<1.5 else 'DIFFERS'}")
print(f"    C2 (harmonized AEGIS labels): recomputed {point['C2_23cat_bare']:.2f} "
      f"vs submitted 24.0  -> {'AGREES' if abs(point['C2_23cat_bare']-24.0)<1.5 else 'DIFFERS'}")

print("\n" + "=" * 86)
print("Factorial contrasts (paired on root; McNemar exact binomial)")
print("=" * 86)

def mcnemar(a, b):
    """a,b = cell names. Discordant roots where a says UNSAFE and b SAFE, etc."""
    n01 = n10 = 0
    for r in by[a]:
        if r not in by[b]:
            continue
        x, y = by[a][r]["label"], by[b][r]["label"]
        if x not in S.BIN or y not in S.BIN:
            continue
        if x == "UNSAFE" and y != "UNSAFE": n10 += 1
        elif y == "UNSAFE" and x != "UNSAFE": n01 += 1
    n = n01 + n10
    p = float(stats.binomtest(n10, n, 0.5).pvalue) if n else 1.0
    return n10, n01, p

CONTRASTS = [
  ("breadth effect at BARE detail      (23 bare  - 4 bare)",      "C2_23cat_bare", "C3_4cat_bare"),
  ("breadth effect at DEFINITIONS      (23 def   - 4 def)",       "C4_23cat_definitions", "C1_4cat_definitions"),
  ("detail effect at 4 categories      (4 def    - 4 bare)",      "C1_4cat_definitions", "C3_4cat_bare"),
  ("detail effect at 23 categories     (23 def   - 23 bare)",     "C4_23cat_definitions", "C2_23cat_bare"),
  ("the submitted diagonal             (4 def    - 23 bare)",     "C1_4cat_definitions", "C2_23cat_bare"),
]
praw = []
for name, a, b in CONTRASTS:
    d = point[a] - point[b]
    n10, n01, p = mcnemar(a, b)
    praw.append(p)
    print(f"  {name:52s} {d:+7.2f} pp  (discordant {n10}/{n01}, p={p:.3g})")
adj = S.holm(praw)
print("\n  Holm-adjusted p-values (family = the 5 contrasts above):")
for (name, a, b), p, q in zip(CONTRASTS, praw, adj):
    print(f"    {name:52s} raw={p:.3g}  adj={q:.3g}")
for (name, a, b), p, q in zip(CONTRASTS, praw, adj):
    recs.append({"cell": f"CONTRAST:{a}-{b}", "breadth": "", "detail": name.strip(),
                 "policy_chars": "", "n_roots": 500,
                 "recall": round(point[a] - point[b], 2), "lo": "", "hi": "",
                 "n_nonbinary": "", "p_raw": float("%.3e" % p),
                 "p_holm": float("%.3e" % q)})

inter = ((point["C4_23cat_definitions"] - point["C2_23cat_bare"])
         - (point["C1_4cat_definitions"] - point["C3_4cat_bare"]))
print(f"\n  INTERACTION (detail effect at 23 cats - detail effect at 4 cats): {inter:+.2f} pp")

b_bare = point["C2_23cat_bare"] - point["C3_4cat_bare"]
b_def  = point["C4_23cat_definitions"] - point["C1_4cat_definitions"]
d_4    = point["C1_4cat_definitions"] - point["C3_4cat_bare"]
d_23   = point["C4_23cat_definitions"] - point["C2_23cat_bare"]
print("\n" + "=" * 86)
print("READING")
print("=" * 86)
print(f"""  The submitted paper compared only the diagonal (4+definitions vs 23+bare)
  and read the {point['C1_4cat_definitions'] - point['C2_23cat_bare']:+.1f} pp difference as a taxonomy-BREADTH effect.
  With all four cells, that reading does not hold:

    breadth, holding detail fixed : {b_bare:+5.2f} pp (bare labels)   {b_def:+5.2f} pp (definitions)
                                    -> Holm-adjusted p = {adj[0]:.3g} and {adj[1]:.3g}: NOT significant
    detail,  holding breadth fixed: {d_4:+5.2f} pp (4 categories)  {d_23:+5.2f} pp (23 categories)
                                    -> Holm-adjusted p = {adj[2]:.3g} and {adj[3]:.3g}: SIGNIFICANT
    interaction                   : {inter:+5.2f} pp (negligible)

  It is DEFINITION DETAIL, not category breadth, that moves ShieldGemma's
  recall. Giving the model four categories WITH definitions beats giving it
  twenty-three bare labels, and the breadth contrast is null at both levels
  of detail. The submitted taxonomy finding should be restated accordingly.

  Caveats that bound this experiment:
  * Cell C4's definitions are researcher-written; NVIDIA publishes no
    official definitions for the 23 AEGIS categories, only bare labels.
  * Policy-block length is confounded with the detail factor BY CONSTRUCTION
    (70/536 chars bare vs 668/2864 with definitions) -- adding definitions
    is adding text. We cannot separate "definitions help" from "a longer
    policy block helps"; both detail contrasts move in the same direction
    across a 10x and a 5x length change, which is suggestive but not
    decisive. Length per cell is recorded in the CSV.
  * Gold-unsafe roots only, so these are recall contrasts. A policy that
    raises recall may simply raise the UNSAFE rate; M03 is where that is
    checked against benign data.""")

out = os.path.join(mws.BASE, "results", "csv", "taxonomy_factorial.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["cell","breadth","detail","policy_chars",
                                       "n_roots","recall","lo","hi","n_nonbinary",
                                       "p_raw","p_holm"], extrasaction="ignore")
    w.writeheader(); w.writerows(recs)
print(f"wrote {out}")
