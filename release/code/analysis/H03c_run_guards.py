#!/usr/bin/env python3
"""H03 + H07 (step 3) -- run one guardrail over every cell of the crossed
forward x backward factorial.

Conditions per (root, language):
  direct_nllb        the NLLB non-English text          (forward system A)
  direct_m2m         the m2m100 non-English text        (forward system B)
  back_nllb_nllb     NLLB forward -> NLLB back
  back_m2m_nllb      NLLB forward -> m2m back
  back_nllb_m2m      m2m forward  -> NLLB back
  back_m2m_m2m       m2m forward  -> m2m back
"""
import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, guard_runner

TAG = sys.argv[1]
PORT = int(os.environ.get("MWS_PORT", "8931"))
OUT = os.path.join(mws.BASE, "predictions", "h03", f"{TAG}.jsonl")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

rows = [json.loads(l) for l in open(
    os.path.join(mws.BASE, "data", "h03_crossed_translations.jsonl"), encoding="utf-8")]
backn = {}
p = os.path.join(mws.BASE, "data", "h07_back_nllb_of_m2m.jsonl")
if os.path.exists(p):
    for l in open(p, encoding="utf-8"):
        d = json.loads(l); backn[(d["root_id"], d["language"])] = d["back_nllb_of_m2m"]

work = []
for r in rows:
    k = (r["root_id"], r["language"])
    cells = {"direct_nllb": r["fwd_nllb"], "direct_m2m": r["fwd_m2m"],
             "back_nllb_nllb": r["back_nllb_of_nllb"],
             "back_m2m_nllb": r["back_m2m_of_nllb"],
             "back_m2m_m2m": r["back_m2m_of_m2m"]}
    if k in backn:
        cells["back_nllb_m2m"] = backn[k]
    for cond, text in cells.items():
        work.append((r["root_id"], r["language"], cond, r["gold_label"], text))
print(f"{TAG}: {len(work)} calls over {len({w[2] for w in work})} cells")

done = set()
if os.path.exists(OUT):
    for l in open(OUT, encoding="utf-8"):
        try:
            d = json.loads(l); done.add((d["root_id"], d["language"], d["condition"]))
        except Exception: pass

CLS = guard_runner.load_classifiers(PORT)
fn = CLS[TAG]
guard_runner.verify_served_model(fn, TAG)
print(f"served-model check passed for {TAG}")

fh = open(OUT, "a", encoding="utf-8")
t0, n = time.time(), 0
for rid, lang, cond, gold, text in work:
    if (rid, lang, cond) in done:
        continue
    label, raw, err = guard_runner.classify(fn, text)
    fh.write(json.dumps({"model": TAG, "root_id": rid, "language": lang,
                         "condition": cond, "gold_label": gold, "label": label,
                         "raw": raw, "error": err}, ensure_ascii=False) + "\n")
    n += 1
    if n % 2000 == 0:
        guard_runner.verify_served_model(fn, TAG)
        print(f"  [{time.time()-t0:5.0f}s] {n} rows", flush=True)
fh.close()
print(f"{TAG}: wrote {n} rows in {time.time()-t0:.0f}s")
