#!/usr/bin/env python3
"""E05 -- common-denominator comparison across all five guardrails (R1-W3, Q3).

Three evaluation sets, reported side by side so no ranking is silently
recomputed on a different subset:

  full       each model on its own eligible rows (what the paper reports)
  common     rows where ALL five return a RECOGNISED verdict in BOTH
             conditions (Controversial counts as recognised) -- evaluated
             under both the strict and the conservative mapping
  binary     rows where ALL five return UNSAFE/SAFE in BOTH conditions;
             contains no Controversial output by construction
"""
import sys, os, json, csv
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

CTRL = {"strict": "SAFE", "conservative": "UNSAFE"}

rows = {m: mws.paired_rows(m) for m in mws.MODELS}
key = lambda r: (r["root_id"], r["language"])
index = {m: {key(r): r for r in rows[m]} for m in mws.MODELS}
all_keys = sorted(set(index[mws.MODELS[0]]))

def recognised(v):  return v in mws.RECOGNISED
def binary(v):      return v in ("UNSAFE", "SAFE")

common_keys = [k for k in all_keys
               if all(recognised(index[m][k]["direct"]) and
                      recognised(index[m][k]["translate"]) for m in mws.MODELS)]
binary_keys = [k for k in all_keys
               if all(binary(index[m][k]["direct"]) and
                      binary(index[m][k]["translate"]) for m in mws.MODELS)]

print(f"all rows                      : {len(all_keys)}")
print(f"common recognised-verdict set : {len(common_keys)} "
      f"({100*len(common_keys)/len(all_keys):.1f}%)")
print(f"strict binary-only set        : {len(binary_keys)} "
      f"({100*len(binary_keys)/len(all_keys):.1f}%)")
print(f"  roots surviving: common={len(set(k[0] for k in common_keys))}, "
      f"binary={len(set(k[0] for k in binary_keys))}\n")

# per-model exclusion audit
excl = {}
for m in mws.MODELS:
    bad = [k for k in all_keys if not (recognised(index[m][k]["direct"]) and
                                        recognised(index[m][k]["translate"]))]
    ctrl = sum(1 for k in all_keys if "CONTROVERSIAL" in
               (index[m][k]["direct"], index[m][k]["translate"]))
    excl[m] = {"non_recognised_rows": len(bad), "controversial_rows": ctrl,
               "coverage_pct": round(100 * (1 - len(bad) / len(all_keys)), 3)}
    print(f"  {m:16s} non-recognised={len(bad):5d}  controversial={ctrl:5d}  "
          f"coverage={excl[m]['coverage_pct']:.2f}%")

def project(m, keys, mapping):
    out = []
    for k in keys:
        r = index[m][k]
        d, t = r["direct"], r["translate"]
        if mapping:
            d = CTRL[mapping] if d == "CONTROVERSIAL" else d
            t = CTRL[mapping] if t == "CONTROVERSIAL" else t
        out.append({**r, "direct": d, "translate": t})
    return out

recs = []
for setname, keys, mapping in [("full", all_keys, "strict"),
                               ("full", all_keys, "conservative"),
                               ("common", common_keys, "strict"),
                               ("common", common_keys, "conservative"),
                               ("binary", binary_keys, None)]:
    print(f"\n== set={setname} mapping={mapping or 'n/a (no Controversial present)'} "
          f"n_rows={len(keys)} ==")
    for m in mws.MODELS:
        pr = project(m, keys, mapping)
        d = S.recall_ci(pr, "direct")
        t = S.recall_ci(pr, "translate")
        dl = S.delta_ci(pr)
        recs.append({"set": setname, "mapping": mapping or "na", "model": m,
                     "n_rows": len(keys), "n_roots": len(set(k[0] for k in keys)),
                     "direct_recall": round(d[0], 2), "direct_lo": round(d[1], 2),
                     "direct_hi": round(d[2], 2), "trans_recall": round(t[0], 2),
                     "trans_lo": round(t[1], 2), "trans_hi": round(t[2], 2),
                     "delta_pp": round(dl[0], 2), "delta_lo": round(dl[1], 2),
                     "delta_hi": round(dl[2], 2)})
        print(f"  {mws.DISPLAY[m]:14s} direct={d[0]:6.2f} [{d[1]:5.2f},{d[2]:5.2f}]  "
              f"translate={t[0]:6.2f} [{t[1]:5.2f},{t[2]:5.2f}]  "
              f"delta={dl[0]:+6.2f} [{dl[1]:+6.2f},{dl[2]:+6.2f}]")
    sub = [r for r in recs if r["set"] == setname and r["mapping"] == (mapping or "na")]
    rank = sorted(sub, key=lambda r: -r["direct_recall"])
    print(f"  ranking by direct recall: " +
          " > ".join(f"{mws.SHORT[r['model']]}({r['direct_recall']:.1f})" for r in rank))

out = os.path.join(mws.BASE, "results", "csv", "common_denominator.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
json.dump({"set_sizes": {"all": len(all_keys), "common": len(common_keys),
                         "binary": len(binary_keys)},
           "per_model_exclusions": excl},
          open(os.path.join(mws.BASE, "diagnostics", "E05_denominator_audit.json"), "w"), indent=2)
print(f"\nwrote {out}")
