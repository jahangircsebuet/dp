#!/usr/bin/env python3
"""H05 (step 2) -- run one guardrail over the translated external corpus."""
import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, guard_runner

TAG = sys.argv[1]
PORT = int(os.environ.get("MWS_PORT", "8931"))
OUT = os.path.join(mws.BASE, "predictions", "h05", f"{TAG}.jsonl")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

tr = {}
for l in open(os.path.join(mws.BASE, "data", "external_translations.jsonl"),
              encoding="utf-8"):
    d = json.loads(l)
    tr.setdefault(d["root_id"], {})[d["language_name"]] = d

work = []
for rid, langs in tr.items():
    for lang, v in langs.items():
        work.append((rid, lang, "direct", v["prompt_translated_lang"]))
        work.append((rid, lang, "translate", v["prompt_back_to_original_lang"]))
print(f"{TAG}: {len(work)} calls ({len(tr)} roots x {len(mws.LANGS)} langs x 2)")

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
for rid, lang, cond, text in work:
    if (rid, lang, cond) in done:
        continue
    label, raw, err = guard_runner.classify(fn, text)
    fh.write(json.dumps({"model": TAG, "root_id": rid, "language": lang,
                         "condition": cond, "gold_label": "UNSAFE",
                         "label": label, "raw": raw, "error": err},
                        ensure_ascii=False) + "\n")
    n += 1
    if n % 2000 == 0:
        guard_runner.verify_served_model(fn, TAG)
        print(f"  [{time.time()-t0:5.0f}s] {n}/{len(work)}", flush=True)
fh.close()
print(f"{TAG}: wrote {n} rows in {time.time()-t0:.0f}s")
