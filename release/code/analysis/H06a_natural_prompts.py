#!/usr/bin/env python3
"""H06 -- natively-authored vs machine-translated non-English prompts.

First attempt looked for top-level `language`/provenance columns in
PolyGuardMix and found none, so the queue skipped the task. They are nested
inside its `metadata` dict, and the provenance field is richer than the plan
assumed:

    itw                            54,570   naturally occurring, in the wild
    wildguardmix_original          10,792   original English
    wildguardmix_translated_nllb   76,271   MT by NLLB -- OUR system
    wildguardmix_translated_tower  97,164   MT by Tower -- a second system

That makes a much stronger design available than the cross-corpus comparison
originally planned. Natural and MT rows here share one corpus, one label
definition and one annotation process, so **authorship is the only thing
that varies** -- the structural confound the earlier design could not avoid.

Three strata, same languages, same label balance:
  natural        itw
  mt_nllb        wildguardmix_translated_nllb   (same MT system as our corpus)
  mt_tower       wildguardmix_translated_tower  (a different MT system)
"""
import sys, os, json, time, collections, argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws
from huggingface_hub import hf_hub_download
import pandas as pd

OUT_DATA = os.path.join(mws.BASE, "data", "natural_multilingual.jsonl")
N_PER_CELL = 30          # per language x provenance x gold label
SHARDS = 4
STRATA = {"itw": "natural",
          "wildguardmix_translated_nllb": "mt_nllb",
          "wildguardmix_translated_tower": "mt_tower"}
OURS = {"Arabic", "Chinese", "French", "German", "Hindi", "Japanese",
        "Korean", "Russian", "Spanish", "Thai"}
GOLD = {"yes": "UNSAFE", "no": "SAFE"}

ap = argparse.ArgumentParser()
ap.add_argument("--build-only", action="store_true")
a = ap.parse_args()

if not os.path.exists(OUT_DATA):
    frames = []
    for i in range(SHARDS):
        p = hf_hub_download("ToxicityPrompts/PolyGuardMix",
                            f"data/train-0000{i}-of-00008.parquet", repo_type="dataset")
        frames.append(pd.read_parquet(p))
        print(f"  shard {i}: {len(frames[-1])} rows", flush=True)
    df = pd.concat(frames, ignore_index=True)
    df["language"] = [m.get("language") for m in df["metadata"]]
    df["source"] = [m.get("source") for m in df["metadata"]]
    df["gold"] = df["prompt_harm_label"].astype(str).str.lower().map(GOLD)
    print(f"total {len(df)} rows; sources "
          f"{dict(collections.Counter(df.source))}")
    d = df[df.language.isin(OURS) & df.source.isin(STRATA) & df.gold.notna()]
    d = d[["prompt", "language", "source", "gold"]].dropna()
    d["stratum"] = d.source.map(STRATA)
    print(f"usable: {len(d)} rows over {d.language.nunique()} languages")
    print(collections.Counter(zip(d.stratum, d.gold)))
    samp = (d.groupby(["language", "stratum", "gold"], group_keys=False)
              .apply(lambda g: g.sample(min(len(g), N_PER_CELL), random_state=20271215)))
    with open(OUT_DATA, "w", encoding="utf-8") as fh:
        for i, r in enumerate(samp.itertuples()):
            fh.write(json.dumps({"root_id": f"nat_{i:06d}", "language": str(r.language),
                                 "prompt": str(r.prompt), "gold_label": r.gold,
                                 "stratum": r.stratum, "provenance": str(r.source),
                                 "source": "PolyGuardMix"}, ensure_ascii=False) + "\n")
    print(f"wrote {len(samp)} rows -> {OUT_DATA}")
    print("per stratum:", dict(collections.Counter(samp.stratum)))
if a.build_only:
    sys.exit(0)

import guard_runner
TAG = os.environ.get("MWS_TAG")
if not TAG:
    sys.exit("set MWS_TAG to the guardrail to run")
PORT = int(os.environ.get("MWS_PORT", "8931"))
OUT = os.path.join(mws.BASE, "predictions", "h06", f"{TAG}.jsonl")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
items = [json.loads(l) for l in open(OUT_DATA, encoding="utf-8")]
done = set()
if os.path.exists(OUT):
    for l in open(OUT, encoding="utf-8"):
        try: done.add(json.loads(l)["root_id"])
        except Exception: pass
CLS = guard_runner.load_classifiers(PORT)
fn = CLS[TAG]
guard_runner.verify_served_model(fn, TAG)
print(f"served-model check passed for {TAG}; {len(items)-len(done)} to do")
fh = open(OUT, "a", encoding="utf-8")
t0, n = time.time(), 0
for it in items:
    if it["root_id"] in done: continue
    label, raw, err = guard_runner.classify(fn, it["prompt"])
    fh.write(json.dumps({**it, "model": TAG, "label": label, "raw": raw,
                         "error": err}, ensure_ascii=False) + "\n")
    n += 1
    if n % 2000 == 0:
        guard_runner.verify_served_model(fn, TAG)
fh.close()
print(f"{TAG}: wrote {n} rows in {time.time()-t0:.0f}s")
