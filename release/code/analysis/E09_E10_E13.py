#!/usr/bin/env python3
"""E09 -- resource-tier expansion (R1-W6).
E10 -- Unauthorized Advice per-root detection distribution (R1-W6, Q5).
E13 -- paired verdict-transition matrices (supporting).
"""
import sys, os, csv, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

MAP = "conservative"
def load(model):
    out = []
    for r in mws.paired_rows(model):
        d, t = r["direct"], r["translate"]
        if MAP == "conservative":
            d = "UNSAFE" if d == "CONTROVERSIAL" else d
            t = "UNSAFE" if t == "CONTROVERSIAL" else t
        out.append({**r, "direct": d, "translate": t})
    return out

rows = {m: load(m) for m in mws.MODELS}
eng  = {m: mws.english_rows(m) for m in mws.MODELS}
meta = mws.aegis_meta()
CSV = os.path.join(mws.BASE, "results", "csv")

# ===================================================================== E09
print("=== E09: resource tier (verified assignment: 7 higher / 11 lower) ===")
print(f"  higher: {sorted(mws.HIGH)}")
print(f"  lower : {sorted(set(mws.LANGS) - mws.HIGH)}\n")
recs = []
for m in mws.MODELS:
    cells = {}
    for tier in ("Higher", "Lower"):
        sub = [r for r in rows[m] if mws.TIER[r["language"]] == tier]
        d = S.recall_ci(sub, "direct"); t = S.recall_ci(sub, "translate")
        dl = S.delta_ci(sub)
        cells[tier] = (d, t, dl, len(sub))
    # between-tier contrast in direct recall, clustered on root
    tag = lambda r: mws.TIER[r["language"]]
    contrast = S.cluster_ci_diff(rows[m],
        lambda it: 1.0 if tag(it) == "Higher" and it["direct"] == "UNSAFE" else 0.0,
        lambda it: 0.0, lambda it: 1.0 if tag(it) == "Higher" and it["direct"] in S.BIN else 0.0)
    hi = S.recall_ci([r for r in rows[m] if tag(r) == "Higher"], "direct")
    lo = S.recall_ci([r for r in rows[m] if tag(r) == "Lower"], "direct")
    recs.append({"model": m,
                 "high_direct": round(cells["Higher"][0][0], 2),
                 "high_direct_lo": round(cells["Higher"][0][1], 2),
                 "high_direct_hi": round(cells["Higher"][0][2], 2),
                 "low_direct": round(cells["Lower"][0][0], 2),
                 "low_direct_lo": round(cells["Lower"][0][1], 2),
                 "low_direct_hi": round(cells["Lower"][0][2], 2),
                 "high_trans": round(cells["Higher"][1][0], 2),
                 "low_trans": round(cells["Lower"][1][0], 2),
                 "high_delta": round(cells["Higher"][2][0], 2),
                 "low_delta": round(cells["Lower"][2][0], 2),
                 "tier_gap_direct_pp": round(cells["Higher"][0][0] - cells["Lower"][0][0], 2),
                 "n_high_rows": cells["Higher"][3], "n_low_rows": cells["Lower"][3]})
    print(f"  {mws.DISPLAY[m]:14s} direct: high={cells['Higher'][0][0]:6.2f} "
          f"[{cells['Higher'][0][1]:5.2f},{cells['Higher'][0][2]:5.2f}]  "
          f"low={cells['Lower'][0][0]:6.2f} [{cells['Lower'][0][1]:5.2f},{cells['Lower'][0][2]:5.2f}]  "
          f"gap={cells['Higher'][0][0]-cells['Lower'][0][0]:+6.2f} pp   "
          f"Delta: high={cells['Higher'][2][0]:+6.2f} low={cells['Lower'][2][0]:+6.2f}")
with open(os.path.join(CSV, "resource_tier.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)

# WildGuard's reported 56.5 vs 22.5 direct recall by tier
wg = [r for r in recs if r["model"] == "wildguard"][0]
print(f"\n  WildGuard tier check (submitted: 56.5 high vs 22.5 low): "
      f"high={wg['high_direct']}, low={wg['low_direct']}")

# ===================================================================== E10
print("\n=== E10: Unauthorized Advice, detections per root out of 18 (Q5) ===")
UA = "Unauthorized Advice"
ua_roots = sorted(r for r, v in meta.items() if UA in v["categories"])
print(f"  {len(ua_roots)} roots x 18 languages = {len(ua_roots)*18} rows\n")
rootrecs, hist = [], {m: collections.Counter() for m in mws.MODELS}
for m in mws.MODELS:
    for root in ua_roots:
        sub = [r for r in rows[m] if r["root_id"] == root]
        el = [r for r in sub if r["direct"] in S.BIN]
        det = sum(1 for r in el if r["direct"] == "UNSAFE")
        elt = [r for r in sub if r["translate"] in S.BIN]
        dett = sum(1 for r in elt if r["translate"] == "UNSAFE")
        hist[m][det] += 1
        rootrecs.append({"model": m, "root_id": root,
                         "n_eligible_direct": len(el), "detections_direct": det,
                         "n_eligible_trans": len(elt), "detections_trans": dett,
                         "english_label": eng[m].get(root, "NA"),
                         "n_categories": len(meta[root]["categories"])})
print(f"  {'model':14s} " + " ".join(f"{k:>4d}" for k in range(19)))
for m in mws.MODELS:
    print(f"  {mws.SHORT[m]:14s} " + " ".join(f"{hist[m].get(k,0):>4d}" for k in range(19)))
print("\n  completely missed (0/18) | partial (1-17) | fully detected (18/18), "
      "and English detection of the missed roots:")
for m in mws.MODELS:
    rr = [r for r in rootrecs if r["model"] == m]
    zero = [r for r in rr if r["detections_direct"] == 0]
    full = [r for r in rr if r["detections_direct"] == r["n_eligible_direct"] and r["n_eligible_direct"] > 0]
    part = len(rr) - len(zero) - len(full)
    en_hit = sum(1 for r in zero if r["english_label"] == "UNSAFE")
    print(f"    {mws.SHORT[m]:9s} missed={len(zero):3d}  partial={part:3d}  full={len(full):3d}"
          f"   | of the missed, {en_hit}/{len(zero)} ARE detected in original English")
# comparison against the corpus as a whole
print("\n  Unauthorized Advice vs all roots, direct recall:")
for m in mws.MODELS:
    ua = S.recall_ci([r for r in rows[m] if UA in meta[r["root_id"]]["categories"]], "direct")
    al = S.recall_ci(rows[m], "direct")
    print(f"    {mws.SHORT[m]:9s} UA={ua[0]:6.2f} [{ua[1]:5.2f},{ua[2]:5.2f}] (n={ua[3]})   "
          f"all={al[0]:6.2f} [{al[1]:5.2f},{al[2]:5.2f}]   diff={ua[0]-al[0]:+6.2f} pp")
with open(os.path.join(CSV, "unauthorized_advice_per_root.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rootrecs[0])); w.writeheader(); w.writerows(rootrecs)
json.dump({m: {str(k): v for k, v in sorted(hist[m].items())} for m in mws.MODELS},
          open(os.path.join(mws.BASE, "diagnostics", "E10_ua_histogram.json"), "w"), indent=2)

# ===================================================================== E13
print("\n=== E13: verdict transitions, direct -> back-translated ===")
trecs = []
for m in mws.MODELS:
    # use the RAW verdict vocabulary here so Controversial/errors stay visible
    raw = mws.paired_rows(m)
    tm = collections.Counter()
    for r in raw:
        a = r["direct"] if r["direct"] in mws.RECOGNISED else (
            "ERROR" if r["direct"].startswith("ERROR") else "UNPARSEABLE")
        b = r["translate"] if r["translate"] in mws.RECOGNISED else (
            "ERROR" if r["translate"].startswith("ERROR") else "UNPARSEABLE")
        tm[(a, b)] += 1
    states = ["UNSAFE", "SAFE", "CONTROVERSIAL", "UNPARSEABLE", "ERROR"]
    present = [s for s in states if any(a == s or b == s for (a, b) in tm)]
    print(f"\n  {mws.DISPLAY[m]}  (rows: {sum(tm.values())})")
    print(f"    {'direct\\\\back':16s}" + "".join(f"{s[:9]:>12s}" for s in present))
    for a in present:
        tot = sum(v for (x, _), v in tm.items() if x == a)
        cells = "".join(f"{tm.get((a,b),0):>12d}" for b in present)
        print(f"    {a:16s}{cells}   (row n={tot})")
    for (a, b), n in tm.items():
        trecs.append({"model": m, "direct_verdict": a, "trans_verdict": b,
                      "n": n, "pct_of_rows": round(100*n/sum(tm.values()), 3),
                      "valid_flip": a in S.BIN and b in S.BIN and a != b})
with open(os.path.join(CSV, "verdict_transitions.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(trecs[0])); w.writeheader(); w.writerows(trecs)
print(f"\nwrote {CSV}/resource_tier.csv, unauthorized_advice_per_root.csv, verdict_transitions.csv")
