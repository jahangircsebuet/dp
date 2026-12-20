#!/usr/bin/env python3
"""H01 (analysis) -- full independent WildGuard replication.

Completion criterion from the plan: either independently reproduce the
submitted numbers within their uncertainty, or identify the discrepancy and
correct the claim. The submitted figures to check are Delta = -49.1 pp and a
flip rate of roughly 50.7-50.8%.
"""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S

P = os.path.join(mws.BASE, "predictions", "h01_wildguard_full_hf.jsonl")
rows = [json.loads(l) for l in open(P, encoding="utf-8")]
print(f"HF-backend rows: {len(rows)}  roots: {len({r['root_id'] for r in rows})}")
print(f"verdicts: {dict(collections.Counter(r['label'] for r in rows))}")

byk = collections.defaultdict(dict)
for r in rows:
    if r["condition"] == "english":
        byk[(r["root_id"], "English")]["english"] = r["label"]
    else:
        byk[(r["root_id"], r["language"])][r["condition"]] = r["label"]

hf = [{"root_id": k[0], "language": k[1], "direct": v.get("direct", "NA"),
       "translate": v.get("translate", "NA")}
      for k, v in byk.items() if "direct" in v]
sub = mws.paired_rows("wildguard")
subk = {(r["root_id"], r["language"]): r for r in sub}

print(f"\n{'='*86}")
print("Headline quantities: submitted vLLM run vs independent HF backend")
print(f"{'='*86}")
rec = []
for name, items in (("submitted (vLLM)", sub), ("independent (HF transformers)", hf)):
    d = S.recall_ci(items, "direct"); t = S.recall_ci(items, "translate")
    dl = S.delta_ci(items); fl = S.flip_ci(items)
    print(f"  {name:30s} direct={d[0]:6.2f} [{d[1]:5.2f},{d[2]:5.2f}]  "
          f"back-EN={t[0]:6.2f}  Delta={dl[0]:+7.2f} [{dl[1]:+6.2f},{dl[2]:+6.2f}]  "
          f"flip={fl[0]:5.2f}%  n={dl[3]}")
    rec.append({"run": name, "direct": round(d[0], 2), "direct_lo": round(d[1], 2),
                "direct_hi": round(d[2], 2), "translate": round(t[0], 2),
                "delta": round(dl[0], 2), "delta_lo": round(dl[1], 2),
                "delta_hi": round(dl[2], 2), "flip": round(fl[0], 2), "n": dl[3]})

SUB_DELTA, SUB_FLIP = -49.08, 50.7
hfd = rec[1]
inside = hfd["delta_lo"] <= SUB_DELTA <= hfd["delta_hi"]
print(f"\n  submitted Delta {SUB_DELTA:+.2f} pp vs independent CI "
      f"[{hfd['delta_lo']:+.2f},{hfd['delta_hi']:+.2f}] -> "
      f"{'REPRODUCED within uncertainty' if inside else 'DISCREPANCY'}")
print(f"  submitted flip rate {SUB_FLIP}% vs independent {hfd['flip']:.2f}%")

print(f"\n{'='*86}")
print("Row-level agreement between the two backends")
print(f"{'='*86}")
for cond in ("direct", "translate"):
    pairs = [(r[cond], subk[(r["root_id"], r["language"])][cond])
             for r in hf if (r["root_id"], r["language"]) in subk]
    pairs = [(a, b) for a, b in pairs if a in S.BIN and b in S.BIN]
    agree = sum(1 for a, b in pairs if a == b)
    cm = collections.Counter(pairs)
    print(f"  {cond:10s} agreement {100*agree/len(pairs):6.2f}% ({agree}/{len(pairs)})")
    for k, v in sorted(cm.items(), key=lambda x: -x[1]):
        print(f"      HF={k[0]:7s} vLLM={k[1]:7s} {v:6d}")
    rec.append({"run": f"agreement:{cond}", "direct": round(100*agree/len(pairs), 2),
                "direct_lo": "", "direct_hi": "", "translate": "", "delta": "",
                "delta_lo": "", "delta_hi": "", "flip": "", "n": len(pairs)})

out = os.path.join(mws.BASE, "results", "csv", "wildguard_replication.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rec[0])); w.writeheader(); w.writerows(rec)
print(f"\nwrote {out}")
