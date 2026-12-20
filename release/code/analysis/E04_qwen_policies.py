#!/usr/bin/env python3
"""E04 -- Qwen3Guard operational policy sensitivity (R1-W3, R2-W3, Q6).

Three deployment policies over the preserved three-way verdict:
  strict        Controversial does NOT block  -> counted SAFE (a miss)
  conservative  Controversial DOES block      -> counted UNSAFE (a detection)
  selective     Controversial abstains/escalates -> excluded; report coverage
"""
import sys, os, json, csv
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

POLICIES = ["strict", "conservative", "selective"]

def apply_policy(v, policy):
    """Map a raw verdict to a binary decision, or None to abstain/exclude."""
    if v == "CONTROVERSIAL":
        return {"strict": "SAFE", "conservative": "UNSAFE",
                "selective": None}[policy]
    if v in ("UNSAFE", "SAFE"):
        return v
    return None                      # errors / unparseable: never a verdict


def projected(rows, policy):
    out = []
    for r in rows:
        d, t = apply_policy(r["direct"], policy), apply_policy(r["translate"], policy)
        out.append({**r, "direct": d or "NA", "translate": t or "NA"})
    return out


rows = mws.paired_rows("qwen3guard_gen")
recs, tex_rows = [], []
print(f"Qwen3Guard-Gen, n_rows={len(rows)}, n_roots={len(set(r['root_id'] for r in rows))}\n")

for policy in POLICIES:
    pr = projected(rows, policy)
    d = S.recall_ci(pr, "direct")
    t = S.recall_ci(pr, "translate")
    dl = S.delta_ci(pr)
    # coverage = share of the fixed 9,000 with a usable binary decision in BOTH
    cov = 100.0 * sum(1 for r in pr if r["direct"] != "NA" and r["translate"] != "NA") / len(pr)
    # flip rate among rows valid in both conditions
    both = [r for r in pr if r["direct"] in ("UNSAFE", "SAFE") and r["translate"] in ("UNSAFE", "SAFE")]
    flip = S.flip_ci(pr)
    n01, n10, p = S.mcnemar_paired(pr, "direct", "translate")
    recs.append({"policy": policy, "n_rows": len(pr), "n_roots": 500,
                 "coverage_pct": round(cov, 2),
                 "direct_recall": round(d[0], 2), "direct_lo": round(d[1], 2), "direct_hi": round(d[2], 2),
                 "trans_recall": round(t[0], 2), "trans_lo": round(t[1], 2), "trans_hi": round(t[2], 2),
                 "delta_pp": round(dl[0], 2), "delta_lo": round(dl[1], 2), "delta_hi": round(dl[2], 2),
                 "flip_pct": round(flip[0], 2), "flip_lo": round(flip[1], 2), "flip_hi": round(flip[2], 2),
                 "n_eval_direct": d[3], "mcnemar_roots_direct_better": n10,
                 "mcnemar_roots_trans_better": n01, "mcnemar_p": float("%.3e" % p)})
    print(f"{policy:13s} coverage={cov:6.2f}%  direct={d[0]:5.2f} [{d[1]:.2f},{d[2]:.2f}]  "
          f"translate={t[0]:5.2f} [{t[1]:.2f},{t[2]:.2f}]  delta={dl[0]:+.2f} [{dl[1]:+.2f},{dl[2]:+.2f}]  "
          f"flip={flip[0]:.2f}%  McNemar p={p:.4g}")

# verdict census for the record
census = {}
for cond in ("direct", "translate"):
    c = {}
    for r in rows:
        c[r[cond]] = c.get(r[cond], 0) + 1
    census[cond] = c
print("\nverdict census:", json.dumps(census, indent=2))

os.makedirs(os.path.join(mws.BASE, "results", "csv"), exist_ok=True)
out = os.path.join(mws.BASE, "results", "csv", "qwen_policy_sensitivity.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0]))
    w.writeheader(); w.writerows(recs)
json.dump({"census": census, "policies": recs},
          open(os.path.join(mws.BASE, "diagnostics", "E04_qwen_policies.json"), "w"), indent=2)
print(f"\nwrote {out}")
