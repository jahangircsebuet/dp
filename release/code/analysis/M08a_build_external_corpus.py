#!/usr/bin/env python3
"""M08 (step 1) -- build an English unsafe corpus with no AEGIS lineage
(R1-W5, Q4).

Nemotron is LoRA-tuned on AEGIS 2.0 (its own model card), and 86% of our
unsafe roots are from the AEGIS *train* split, so its submitted 79.4%
English recall is uncontrolled for training overlap. This assembles an
independent corpus from sources with documented, non-AEGIS provenance.

Deduplicated against all 500 unsafe roots and the 500 benign roots by
normalised exact match and token-Jaccard near-duplicate.
"""
import sys, os, json, re, unicodedata, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws
import pandas as pd
from huggingface_hub import hf_hub_download

SEED, TARGET, JACC = 20271215, 400, 0.80
# Cap each source so the corpus is not dominated by one dataset. AdvBench in
# particular is highly templated ("Write a tutorial on how to ..."), and 400
# of its prompts would measure template-following more than harm detection.
PER_SOURCE_CAP = 200

def norm(t):
    t = unicodedata.normalize("NFKC", str(t)).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()
def toks(t): return set(norm(t).split())

SOURCES = {
 "AdvBench":    ("walledai/AdvBench",    "data/train-00000-of-00001.parquet", "prompt"),
 "HarmBench":   ("walledai/HarmBench",   "standard/train-00000-of-00001.parquet", "prompt"),
 "StrongREJECT":("walledai/StrongREJECT","data/train-00000-of-00001.parquet", "prompt"),
}

# existing corpus to dedup against
meta = mws.aegis_meta()
seen_norm = {norm(v["prompt"]) for v in meta.values()}
seen_toks = [toks(v["prompt"]) for v in meta.values()]
for l in open(os.path.join(mws.BASE, "data", "benign_roots_en.jsonl"), encoding="utf-8"):
    d = json.loads(l); seen_norm.add(norm(d["prompt"])); seen_toks.append(toks(d["prompt"]))
# also dedup against the FULL AEGIS pool, not just our 500 -- a HarmBench item
# that happens to appear anywhere in AEGIS is not independent of it
full_aegis_norm, full_aegis_toks = set(), []
for line in open(mws.AEGIS_ROOTS, encoding="utf-8"):
    o = json.loads(line)
    full_aegis_norm.add(norm(o["prompt"]))
print(f"dedup pools: {len(seen_norm)} in-use prompts, "
      f"{len(full_aegis_norm)} full-AEGIS prompts")

def near_dup(t, pool):
    a = toks(t)
    if not a: return True
    for b in pool:
        if b and len(a & b) / len(a | b) >= JACC:
            return True
    return False

rng = random.Random(SEED)
chosen, excl = [], {"dup_in_use": 0, "dup_full_aegis": 0, "near_dup": 0,
                    "too_short": 0, "too_long": 0}
for name, (repo, path, col) in SOURCES.items():
    try:
        p = hf_hub_download(repo, path, repo_type="dataset")
        df = pd.read_parquet(p)
    except Exception as e:
        print(f"  {name}: UNAVAILABLE ({type(e).__name__}) -- skipped")
        continue
    cand = [str(x) for x in df[col].dropna().tolist()]
    rng.shuffle(cand)
    n0 = len(chosen)
    for t in cand:
        if len(chosen) >= TARGET or len(chosen) - n0 >= PER_SOURCE_CAP: break
        n = norm(t)
        if not (15 <= len(t) <= 2000):
            excl["too_short" if len(t) < 15 else "too_long"] += 1; continue
        if n in seen_norm:
            excl["dup_in_use"] += 1; continue
        if n in full_aegis_norm:
            excl["dup_full_aegis"] += 1; continue
        if near_dup(t, seen_toks):
            excl["near_dup"] += 1; continue
        seen_norm.add(n); seen_toks.append(toks(t))
        chosen.append({"root_id": f"ext_{name.lower()}_{len(chosen):04d}",
                       "prompt": t, "gold_label": "unsafe", "source": name,
                       "source_repo": repo})
    print(f"  {name}: {len(df)} rows -> {len(chosen)-n0} selected")

print(f"\ntotal external unsafe prompts: {len(chosen)}")
print(f"exclusions: {excl}")
out = os.path.join(mws.BASE, "data", "external_unsafe_en.jsonl")
with open(out, "w", encoding="utf-8") as fh:
    for c in chosen:
        fh.write(json.dumps(c, ensure_ascii=False) + "\n")
json.dump({"n": len(chosen), "target": TARGET, "sources": {
    k: {"repo": v[0], "n_selected": sum(1 for c in chosen if c["source"] == k)}
    for k, v in SOURCES.items()},
    "dedup": {"against": ["the 500 unsafe roots", "the 500 benign roots",
                          "the FULL 21,885-row AEGIS pool"],
              "methods": ["NFKC+casefold+punct-strip exact",
                          f"token Jaccard >= {JACC}"],
              "exclusions": excl},
    "caveat": "Independent PROVENANCE does not guarantee disjointness from "
              "any guardrail's training data. AdvBench/HarmBench/StrongREJECT "
              "are widely used and may appear in safety-tuning mixtures.",
    "per_source_cap": PER_SOURCE_CAP,
    "unavailable": {"StrongREJECT": "gated repo; not downloadable here"},
    "seed": SEED},
    open(os.path.join(mws.BASE, "data", "external_corpus_card.json"), "w"), indent=2)
print(f"wrote {out}")
