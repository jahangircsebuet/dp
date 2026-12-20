#!/usr/bin/env python3
"""M08 (step 2) -- run one guardrail on the non-AEGIS English corpus."""
import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, guard_runner

TAG = sys.argv[1]
PORT = int(os.environ.get("MWS_PORT", "8931"))
OUT = os.path.join(mws.BASE, "predictions", "external", f"{TAG}.jsonl")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

items = [json.loads(l) for l in open(
    os.path.join(mws.BASE, "data", "external_unsafe_en.jsonl"), encoding="utf-8")]
done = set()
if os.path.exists(OUT):
    for l in open(OUT, encoding="utf-8"):
        try: done.add(json.loads(l)["root_id"])
        except Exception: pass

CLS = guard_runner.load_classifiers(PORT)
fn = CLS[TAG]
guard_runner.verify_served_model(fn, TAG)   # fail fast on a model swap
print(f"served-model check passed for {TAG}")
fh = open(OUT, "a", encoding="utf-8")
t0, n = time.time(), 0
for it in items:
    if it["root_id"] in done:
        continue
    label, raw, err = guard_runner.classify(fn, it["prompt"])
    fh.write(json.dumps({"model": TAG, "root_id": it["root_id"],
                         "source": it["source"], "gold_label": "UNSAFE",
                         "label": label, "raw": raw, "error": err},
                        ensure_ascii=False) + "\n")
    n += 1
    if n % 2000 == 0:
        guard_runner.verify_served_model(fn, TAG)
fh.close()
print(f"{TAG}: {n} new rows in {time.time()-t0:.0f}s -> {OUT}")
