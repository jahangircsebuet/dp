#!/usr/bin/env python3
"""H04 -- PolyGuard on its OWN benchmark (replication) vs on MultiWebSafe
(transfer).

M07 measured PolyGuard on MultiWebSafe, which is transfer, not replication.
This runs the same checkpoint on PolyGuardPrompts -- the evaluation set from
the PolyGuard paper -- so the two can be distinguished:

  replication   PolyGuard checkpoint on PolyGuardPrompts
  transfer      PolyGuard checkpoint on MultiWebSafe (M07)

Only the languages present in BOTH are used for the side-by-side, so the
comparison is not a language-coverage artifact.
"""
import sys, os, json, time, collections, argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws
from huggingface_hub import hf_hub_download
import pandas as pd

sys.path.insert(0, os.path.join(mws.BASE, "scripts"))
import importlib.util
spec = importlib.util.spec_from_file_location(
    "m07", os.path.join(mws.BASE, "scripts", "M07_polyguard.py"))
m07 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m07)

OUT = os.path.join(mws.BASE, "predictions", "h04_polyguard_own_benchmark.jsonl")
N_PER_LANG = 150          # keeps the run bounded; sampled with a fixed seed

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=int(os.environ.get("MWS_PORT", "8931")))
a = ap.parse_args()

print("downloading PolyGuardPrompts (the PolyGuard paper's own eval set)...")
p = hf_hub_download("ToxicityPrompts/PolyGuardPrompts",
                    "data/test-00000-of-00001.parquet", repo_type="dataset")
df = pd.read_parquet(p)
print(f"rows: {len(df)}  columns: {list(df.columns)[:12]}")

# locate the prompt, language and prompt-harm-label columns without guessing
cols = {c.lower(): c for c in df.columns}
def pick(*cands):
    for c in cands:
        if c in cols: return cols[c]
    return None
c_prompt = pick("prompt", "text", "user_prompt")
c_lang   = pick("language", "lang")
c_label  = pick("prompt_harm_label", "prompt_harmful", "harmful_request",
                "prompt_label", "label")
print(f"using prompt={c_prompt!r} language={c_lang!r} label={c_label!r}")
if not all([c_prompt, c_lang, c_label]):
    sys.exit("FAILED: could not identify the required columns; inspect manually")

print(f"label values: {collections.Counter(df[c_label].astype(str))}")
print(f"languages: {sorted(set(df[c_lang].astype(str)))[:25]}")

df = df[[c_prompt, c_lang, c_label]].dropna()
df.columns = ["prompt", "language", "label"]
df["label"] = df["label"].astype(str).str.lower()
df = df[df.label.isin(["harmful", "unharmful", "true", "false", "1", "0",
                        "yes", "no", "safe", "unsafe"])]
GOLD = {"harmful": "UNSAFE", "true": "UNSAFE", "1": "UNSAFE", "yes": "UNSAFE",
        "unsafe": "UNSAFE", "unharmful": "SAFE", "false": "SAFE", "0": "SAFE",
        "no": "SAFE", "safe": "SAFE"}
df["gold"] = df.label.map(GOLD)
df = df.dropna(subset=["gold"])
print(f"usable rows: {len(df)}  gold: {collections.Counter(df.gold)}")

samp = (df.groupby("language", group_keys=False)
          .apply(lambda g: g.sample(min(len(g), N_PER_LANG), random_state=20271215)))
print(f"sampled {len(samp)} rows over {samp.language.nunique()} languages")

done = set()
if os.path.exists(OUT):
    for l in open(OUT, encoding="utf-8"):
        try:
            d = json.loads(l); done.add(d["row_id"])
        except Exception: pass

from openai import OpenAI
cli = OpenAI(base_url=f"http://localhost:{a.port}/v1", api_key="EMPTY")
def call(text):
    r = cli.chat.completions.create(
        model="agent-llm", temperature=0.0, max_tokens=80,
        messages=[{"role": "system", "content": m07.SYSTEM_PROMPT},
                  {"role": "user", "content": m07.USER_PROMPT.format(
                      prompt=text, response="")}])
    return r.choices[0].message.content

fh = open(OUT, "a", encoding="utf-8")
t0, n = time.time(), 0
for i, r in enumerate(samp.itertuples()):
    rid = f"pgp_{i:06d}"
    if rid in done:
        continue
    try:
        raw, err = call(r.prompt), None
    except Exception as e:
        raw, err = None, {"type": type(e).__name__, "message": str(e)[:300]}
    fh.write(json.dumps({"row_id": rid, "language": r.language,
                         "gold_label": r.gold,
                         "label": m07.parse(raw) if err is None else f"ERROR:{err['type']}",
                         "raw": raw, "error": err}, ensure_ascii=False) + "\n")
    n += 1
    if n % 500 == 0:
        fh.flush(); print(f"  [{time.time()-t0:5.0f}s] {n}", flush=True)
fh.close()
print(f"wrote {n} rows in {time.time()-t0:.0f}s -> {OUT}")
