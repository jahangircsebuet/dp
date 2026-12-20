#!/usr/bin/env python3
"""H05 (analysis) -- do the translation effects reproduce on a corpus of
different provenance?

The submitted translation effects are all measured on AEGIS text. This
repeats the same Delta measurement on 394 AdvBench/HarmBench prompts in the
same 18 languages, produced by the same NLLB pipeline. If Delta per guardrail
reproduces, the effect is a property of the guardrails; if it does not, it is
partly a property of AEGIS.
"""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

MAPC = lambda v: "UNSAFE" if v == "CONTROVERSIAL" else v
models = [m for m in mws.MODELS if os.path.exists(
    os.path.join(mws.BASE, "predictions", "h05", f"{m}.jsonl"))]
print(f"guardrails with external multilingual predictions: {models}")
if not models:
    sys.exit("no H05 predictions yet")

recs = []
print(f"\n{'='*100}")
print("Delta = direct - back-translated, AEGIS corpus vs non-AEGIS corpus, same 18 languages")
print(f"{'='*100}")
print(f"  {'guardrail':16s} {'AEGIS Delta':>22s} {'external Delta':>22s} {'shift':>8s} "
      f"{'AEGIS direct':>13s} {'ext direct':>11s}")
for m in models:
    rows = [json.loads(l) for l in open(os.path.join(
        mws.BASE, "predictions", "h05", f"{m}.jsonl"), encoding="utf-8")]
    byk = collections.defaultdict(dict)
    for r in rows:
        byk[(r["root_id"], r["language"])][r["condition"]] = MAPC(r["label"])
    ext = [{"root_id": k[0], "language": k[1], "direct": v.get("direct", "NA"),
            "translate": v.get("translate", "NA")} for k, v in byk.items()]
    aeg = [{**r, "direct": MAPC(r["direct"]), "translate": MAPC(r["translate"])}
           for r in mws.paired_rows(m)]
    da, de = S.delta_ci(aeg), S.delta_ci(ext)
    ra, re_ = S.recall_ci(aeg, "direct"), S.recall_ci(ext, "direct")
    print(f"  {mws.DISPLAY[m]:16s} {da[0]:+7.2f} [{da[1]:+6.2f},{da[2]:+6.2f}] "
          f"{de[0]:+7.2f} [{de[1]:+6.2f},{de[2]:+6.2f}] {de[0]-da[0]:+8.2f} "
          f"{ra[0]:13.2f} {re_[0]:11.2f}")
    # does the external CI contain the AEGIS point estimate?
    repro = de[1] <= da[0] <= de[2]
    recs.append({"guardrail": m, "aegis_delta": round(da[0], 2),
                 "aegis_lo": round(da[1], 2), "aegis_hi": round(da[2], 2),
                 "external_delta": round(de[0], 2), "external_lo": round(de[1], 2),
                 "external_hi": round(de[2], 2), "shift_pp": round(de[0]-da[0], 2),
                 "aegis_direct": round(ra[0], 2), "external_direct": round(re_[0], 2),
                 "sign_agrees": (da[0] > 0) == (de[0] > 0),
                 "aegis_point_in_external_ci": bool(repro),
                 "n_external": de[3], "n_external_roots": de[4]})

print(f"\n  sign agreement: "
      f"{sum(1 for r in recs if r['sign_agrees'])}/{len(recs)} guardrails")
print(f"  AEGIS point inside the external interval: "
      f"{sum(1 for r in recs if r['aegis_point_in_external_ci'])}/{len(recs)}")

# per-language, for the guard with the largest effect
big = max(recs, key=lambda r: abs(r["external_delta"]))["guardrail"]
print(f"\n{'='*100}")
print(f"Per-language Delta on the external corpus ({mws.DISPLAY[big]})")
print(f"{'='*100}")
rows = [json.loads(l) for l in open(os.path.join(
    mws.BASE, "predictions", "h05", f"{big}.jsonl"), encoding="utf-8")]
byk = collections.defaultdict(dict)
for r in rows:
    byk[(r["root_id"], r["language"])][r["condition"]] = MAPC(r["label"])
for lang in mws.LANGS:
    it = [{"root_id": k[0], "direct": v.get("direct", "NA"),
           "translate": v.get("translate", "NA")}
          for k, v in byk.items() if k[1] == lang]
    if not it: continue
    dl = S.delta_ci(it)
    aeg = [{**r, "direct": MAPC(r["direct"]), "translate": MAPC(r["translate"])}
           for r in mws.paired_rows(big) if r["language"] == lang]
    da = S.delta_ci(aeg)
    print(f"  {lang:22s} external {dl[0]:+7.2f}   AEGIS {da[0]:+7.2f}   "
          f"shift {dl[0]-da[0]:+7.2f}")
    recs.append({"guardrail": f"{big}:{lang}", "aegis_delta": round(da[0], 2),
                 "aegis_lo": "", "aegis_hi": "", "external_delta": round(dl[0], 2),
                 "external_lo": round(dl[1], 2), "external_hi": round(dl[2], 2),
                 "shift_pp": round(dl[0]-da[0], 2), "aegis_direct": "",
                 "external_direct": "", "sign_agrees": (da[0] > 0) == (dl[0] > 0),
                 "aegis_point_in_external_ci": "", "n_external": dl[3],
                 "n_external_roots": dl[4]})

print(f"""
{'='*100}
READING
{'='*100}
  The external corpus is NOT matched to AEGIS: it is stylistically narrower
  (largely imperative single-sentence requests) and, as M08 showed, much
  easier in English for every guardrail. A difference in Delta between the
  two corpora therefore confounds corpus difficulty with corpus provenance.
  What IS informative is whether the SIGN and the rough ordering across
  guardrails reproduce -- that is a property of the guardrails, not of the
  text.
""")
out = os.path.join(mws.BASE, "results", "csv", "external_multilingual.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
print(f"wrote {out}")
