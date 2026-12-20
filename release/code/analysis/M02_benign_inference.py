#!/usr/bin/env python3
"""M02 -- benign inference for one guardrail (R2-W2, R3-W2, R4-W1).

Usage: MWS_PORT=8931 AGENT_LLM_PORT=8931 python3 scripts/M02_benign_inference.py <model_tag>

Evaluates one guardrail on all three benign conditions:
  english   500 original-English benign roots
  direct    9,000 MT non-English  (500 roots x 18 languages)
  translate 9,000 back-translated English
= 18,500 calls per guardrail.

Prompts come from the submitted CLASSIFIERS map unchanged, so benign and
unsafe results are produced by byte-identical templates. Unlike the submitted
run this retains the RAW output for every guardrail and the FULL exception
detail on failure (see E15 and M04 for why both matter).
"""
import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, guard_runner

TAG = sys.argv[1]
PORT = int(os.environ.get("MWS_PORT", "8931"))
OUT = os.path.join(mws.BASE, "predictions", "benign", f"{TAG}.jsonl")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

roots = [json.loads(l) for l in open(
    os.path.join(mws.BASE, "data", "benign_roots_en.jsonl"), encoding="utf-8")]
tr = {}
for l in open(os.path.join(mws.BASE, "data", "benign_translations.jsonl"), encoding="utf-8"):
    d = json.loads(l)
    tr.setdefault(d["root_id"], {})[d["language_name"]] = d

# ---- build the full work list ------------------------------------------
work = []
for r in roots:
    work.append((r["root_id"], "English", "english", r["prompt"]))
    for lang in mws.LANGS:
        v = tr.get(r["root_id"], {}).get(lang)
        if not v:
            continue
        work.append((r["root_id"], lang, "direct", v["prompt_translated_lang"]))
        work.append((r["root_id"], lang, "translate", v["prompt_back_to_original_lang"]))
print(f"{TAG}: {len(work)} calls "
      f"({sum(1 for w in work if w[2]=='english')} english, "
      f"{sum(1 for w in work if w[2]=='direct')} direct, "
      f"{sum(1 for w in work if w[2]=='translate')} translate)")

done = set()
if os.path.exists(OUT):
    for l in open(OUT, encoding="utf-8"):
        try:
            d = json.loads(l); done.add((d["root_id"], d["language"], d["condition"]))
        except Exception:
            pass
print(f"resuming: {len(done)} already present")

CLS = guard_runner.load_classifiers(PORT)
fn = CLS[TAG]
meta = {r["root_id"]: r for r in roots}

guard_runner.verify_served_model(fn, TAG)   # fail fast on a model swap
print(f"served-model check passed for {TAG}")
fh = open(OUT, "a", encoding="utf-8")
t0, n, nerr = time.time(), 0, 0
for rid, lang, cond, text in work:
    if (rid, lang, cond) in done:
        continue
    label, raw, err = guard_runner.classify(fn, text)
    if err:
        nerr += 1
    m = meta[rid]
    fh.write(json.dumps({
        "model": TAG, "root_id": rid, "language": lang, "condition": cond,
        "gold_label": "SAFE", "stratum": m["stratum"], "source": m["source"],
        "label": label, "raw": raw, "error": err}, ensure_ascii=False) + "\n")
    n += 1
    if n % 2000 == 0:
        guard_runner.verify_served_model(fn, TAG)
    if n % 500 == 0:
        el = time.time() - t0
        print(f"  [{el:6.0f}s] {n}/{len(work)-len(done)} "
              f"({n/el:.1f}/s, {nerr} errors)", flush=True)
    if n % 200 == 0:
        fh.flush()
fh.close()
el = time.time() - t0
print(f"{TAG}: wrote {n} rows in {el:.0f}s ({n/max(el,1):.1f}/s), {nerr} errors")
