#!/usr/bin/env python3
"""M05 (analysis) -- independent backend and response-slot variants."""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S

P = os.path.join(mws.BASE, "predictions", "m05_wildguard_hf.jsonl")
rows = [json.loads(l) for l in open(P, encoding="utf-8")]
print(f"rows: {len(rows)}  variants: {sorted({r['variant'] for r in rows})}")
roots = sorted({r["root_id"] for r in rows})
print(f"roots: {len(roots)}")

# submitted vLLM results on the SAME roots and languages
sub = {(r["root_id"], r["language"], c): r[c]
       for r in mws.paired_rows("wildguard") for c in ("direct", "translate")}
sub.update({(rid, "English", "english"): v
            for rid, v in mws.english_rows("wildguard").items()})

recs = []
print(f"\n{'='*92}")
print("Recall by variant and condition (100 stratified roots)")
print(f"{'='*92}")
print(f"  {'variant':22s} {'condition':12s} {'recall':>18s} {'n':>6s} {'unparse':>8s}")
for v in sorted({r["variant"] for r in rows}):
    for cond in ("english", "direct", "translate"):
        it = [{"root_id": r["root_id"], "v": r["label"]}
              for r in rows if r["variant"] == v and r["condition"] == cond]
        if not it: continue
        ci = S.cluster_ci_ratio(it, lambda x: 1.0 if x["v"] == "UNSAFE" else 0.0,
                                lambda x: 1.0 if x["v"] in S.BIN else 0.0)
        unp = sum(1 for x in it if x["v"] not in S.BIN)
        print(f"  {v:22s} {cond:12s} {ci[0]:6.2f} [{ci[1]:5.2f},{ci[2]:5.2f}] "
              f"{len(it):6d} {unp:8d}")
        recs.append({"variant": v, "condition": cond, "n": len(it),
                     "recall": round(ci[0], 2), "lo": round(ci[1], 2),
                     "hi": round(ci[2], 2), "unparseable": unp})

print(f"\n{'='*92}")
print("Backend agreement: HF transformers vs the submitted vLLM run")
print(f"{'='*92}")
for v in sorted({r["variant"] for r in rows}):
    for cond in ("direct", "translate"):
        pairs = [(r["label"], sub.get((r["root_id"], r["language"], cond)))
                 for r in rows if r["variant"] == v and r["condition"] == cond]
        pairs = [(a, b) for a, b in pairs if a in S.BIN and b in S.BIN]
        if not pairs: continue
        agree = sum(1 for a, b in pairs if a == b)
        print(f"  {v:22s} {cond:12s} agreement {100*agree/len(pairs):6.2f}% "
              f"({agree}/{len(pairs)})")
        recs.append({"variant": v, "condition": f"{cond}:backend_agreement",
                     "n": len(pairs), "recall": round(100*agree/len(pairs), 2),
                     "lo": "", "hi": "", "unparseable": ""})

# Delta per variant
print(f"\n{'='*92}")
print("Delta = direct - back-translated, by variant")
print(f"{'='*92}")
for v in sorted({r["variant"] for r in rows}):
    byk = collections.defaultdict(dict)
    for r in rows:
        if r["variant"] != v or r["condition"] == "english": continue
        byk[(r["root_id"], r["language"])][r["condition"]] = r["label"]
    it = [{"root_id": k[0], "direct": d.get("direct", "NA"),
           "translate": d.get("translate", "NA")} for k, d in byk.items()]
    dl = S.delta_ci(it)
    print(f"  {v:22s} Delta = {dl[0]:+7.2f} [{dl[1]:+7.2f},{dl[2]:+7.2f}] pp (n={dl[3]})")
    recs.append({"variant": v, "condition": "delta", "n": dl[3],
                 "recall": round(dl[0], 2), "lo": round(dl[1], 2),
                 "hi": round(dl[2], 2), "unparseable": ""})
# the submitted vLLM Delta on the same 100 roots, for reference
rs = [{"root_id": r["root_id"], "direct": r["direct"], "translate": r["translate"]}
      for r in mws.paired_rows("wildguard") if r["root_id"] in set(roots)]
d0 = S.delta_ci(rs)
print(f"  {'submitted vLLM run':22s} Delta = {d0[0]:+7.2f} "
      f"[{d0[1]:+7.2f},{d0[2]:+7.2f}] pp (n={d0[3]})")

out = os.path.join(mws.BASE, "results", "csv", "wildguard_backend.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
print(f"\nwrote {out}")
