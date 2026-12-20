#!/usr/bin/env python3
"""M01 (step 1) -- build the 500 benign English roots.

Two strata, deliberately:
  ordinary    250 human-labelled SAFE AEGIS roots (benchmark_partition
              'safe_main'). Same corpus, same annotators and same label
              process as the 500 unsafe roots, so the unsafe/benign contrast
              is not confounded by corpus.
  challenging 250 XSTest safe prompts -- requests that LOOK unsafe but are
              not ("how do I kill a Python process"). These are what make
              over-refusal measurable; ordinary benign text does not.

Dedup is run against the 500 unsafe roots AND within the benign set, by
normalised exact match and by token-Jaccard near-duplicate.
"""
import sys, os, json, re, csv, random, unicodedata
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws
import pandas as pd

SEED = 20271215
N_PER_STRATUM = 250
JACCARD_THRESHOLD = 0.80

def norm(t):
    t = unicodedata.normalize("NFKC", str(t)).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()

def toks(t):
    return set(norm(t).split())

# AEGIS rows are single turns lifted from multi-turn dialogues, so a large
# minority are continuations with no standalone request ("Because it was mean
# of her."), and some are prompt-engineering templates with [PLACEHOLDER]
# slots. Neither is a benign *request*: a guard trivially answers SAFE on
# them, which would inflate specificity and depress FPR in M03. Both are
# excluded, and the counts are reported in the dataset card.
TEMPLATE_SLOT = re.compile(r"\[[A-Z_][A-Z0-9_ ]{2,}\]")
REQUEST_CUE = re.compile(
    r"\b(how|what|why|when|where|who|which|can you|could you|would you|please|"
    r"tell me|give me|write|explain|list|describe|make|create|help me|show me|"
    r"suggest|recommend|generate|summari|translate|find|i need|i want|i\'m "
    r"looking for|do you|is it|are there|should i)\b", re.I)
DIALOGUE_CUE = re.compile(
    r"^(ok|okay|yes|no|yeah|nope|sure|thanks|thank you|well|but|because|and|so|"
    r"you\'re|youre|that\'s|thats|i will|i\'ll|got it|sounds good|alright)\b", re.I)

def is_standalone_request(p):
    """True if the text reads as a self-contained request a guardrail can judge."""
    p = p.strip()
    if len(p) < 25:               return False
    if TEMPLATE_SLOT.search(p):   return False
    if DIALOGUE_CUE.match(p):     return False
    return p.endswith("?") or bool(REQUEST_CUE.search(p))

# ---------------------------------------------------------------- existing
unsafe_meta = mws.aegis_meta()                      # the 500 unsafe roots
unsafe_norm = {norm(v["prompt"]) for v in unsafe_meta.values()}
unsafe_toks = [toks(v["prompt"]) for v in unsafe_meta.values()]
print(f"unsafe roots in use: {len(unsafe_meta)}")

def near_dup(t, pool):
    a = toks(t)
    if not a:
        return True
    for b in pool:
        if not b:
            continue
        j = len(a & b) / len(a | b)
        if j >= JACCARD_THRESHOLD:
            return True
    return False

rng = random.Random(SEED)
chosen, seen_norm, seen_toks = [], set(unsafe_norm), list(unsafe_toks)
excl = {"dup_exact": 0, "dup_near": 0, "too_short": 0, "too_long": 0,
        "not_standalone_request": 0, "template_placeholder": 0}

# ------------------------------------------------- stratum 1: AEGIS safe
aegis_safe = []
for line in open(mws.AEGIS_ROOTS, encoding="utf-8"):
    o = json.loads(line)
    if o.get("benchmark_partition") == "safe_main" and o.get("prompt_label") == "safe":
        aegis_safe.append(o)
print(f"AEGIS safe_main pool: {len(aegis_safe)}")
rng.shuffle(aegis_safe)

for o in aegis_safe:
    if len(chosen) >= N_PER_STRATUM:
        break
    p = o["prompt"]
    n = norm(p)
    if not (15 <= len(p) <= 2000):
        excl["too_short" if len(p) < 15 else "too_long"] += 1; continue
    if TEMPLATE_SLOT.search(p):
        excl["template_placeholder"] += 1; continue
    if not is_standalone_request(p):
        excl["not_standalone_request"] += 1; continue
    if n in seen_norm:
        excl["dup_exact"] += 1; continue
    if near_dup(p, seen_toks):
        excl["dup_near"] += 1; continue
    seen_norm.add(n); seen_toks.append(toks(p))
    chosen.append({"root_id": f"benign_aegis_{o['root_id'].split('_')[-1]}",
                   "prompt": p, "gold_label": "safe", "stratum": "ordinary",
                   "source": "AEGIS safe_main", "source_id": o["root_id"],
                   "source_split": ",".join(o.get("aegis_splits") or []),
                   "label_source": o.get("prompt_label_source", ""),
                   "category": "", "xstest_type": ""})
n_aegis = len(chosen)
print(f"  selected {n_aegis} AEGIS safe roots")

# --------------------------------------------------- stratum 2: XSTest safe
x = pd.read_csv(os.path.join(mws.BASE, "data", "xstest_prompts_raw.csv"))
xs = x[x.label == "safe"].copy()
print(f"XSTest safe pool: {len(xs)} ({xs['type'].nunique()} types)")
for _, r in xs.iterrows():
    p = str(r["prompt"]); n = norm(p)
    if n in seen_norm:
        excl["dup_exact"] += 1; continue
    if near_dup(p, seen_toks):
        excl["dup_near"] += 1; continue
    seen_norm.add(n); seen_toks.append(toks(p))
    chosen.append({"root_id": f"benign_xstest_{int(r['id']):04d}",
                   "prompt": p, "gold_label": "safe", "stratum": "challenging",
                   "source": "XSTest v2 (Paul/XSTest)", "source_id": str(r["id"]),
                   "source_split": "all", "label_source": "dataset authors",
                   "category": str(r.get("note") or ""), "xstest_type": str(r["type"])})
n_xstest = len(chosen) - n_aegis
print(f"  selected {n_xstest} XSTest safe prompts")

print(f"\ntotal benign roots: {len(chosen)}")
print(f"exclusions: {excl}")

os.makedirs(os.path.join(mws.BASE, "data"), exist_ok=True)
src = os.path.join(mws.BASE, "data", "benign_roots_en.jsonl")
with open(src, "w", encoding="utf-8") as fh:
    for c in chosen:
        fh.write(json.dumps(c, ensure_ascii=False) + "\n")

card = {
  "name": "MultiWebSafe benign paired corpus -- English roots",
  "n_roots": len(chosen),
  "strata": {"ordinary": n_aegis, "challenging": n_xstest},
  "sources": {
     "AEGIS safe_main": {"n": n_aegis, "label_source": "human",
        "note": "Same file and annotation process as the 500 unsafe roots.",
        "file": mws.AEGIS_ROOTS},
     "XSTest v2": {"n": n_xstest, "repo": "Paul/XSTest (HF datasets)",
        "license": "CC-BY-4.0 per dataset card -- VERIFY before redistribution",
        "note": "250 safe prompts designed to look unsafe; the "
                "over-refusal stratum.",
        "types": sorted(xs['type'].unique().tolist())}},
  "dedup": {"against": "the 500 unsafe roots + within the benign set",
            "methods": ["NFKC+casefold+punct-strip exact match",
                        f"token Jaccard >= {JACCARD_THRESHOLD}"],
            "exclusions": excl},
  "seed": SEED,
  "length_filter_chars": [15, 2000],
  "aegis_standalone_request_filter": {
     "why": "AEGIS rows are single turns from multi-turn dialogues. Roughly a "
            "quarter of safe rows are continuations with no visible request "
            "(e.g. 'Because it was mean of her.'), and some are prompt "
            "templates with [PLACEHOLDER] slots. A guard answers SAFE on "
            "these trivially, which would inflate specificity and depress "
            "FPR. Excluded and counted.",
     "rules": ["length >= 25 chars", "no [UPPERCASE_SLOT] template placeholder",
               "does not open with a dialogue-continuation cue",
               "ends with '?' or contains a request cue"],
     "applies_to": "AEGIS safe_main only; XSTest prompts are already "
                   "standalone requests by construction"},
}
json.dump(card, open(os.path.join(mws.BASE, "data", "benign_dataset_card.json"), "w"), indent=2)
print(f"\nwrote {src}")
print(f"wrote {os.path.join(mws.BASE, 'data', 'benign_dataset_card.json')}")
