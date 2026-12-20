#!/usr/bin/env python3
"""E11 -- Amharic translation-quality / failure attribution (R1-W1, R2-W4, Q7).
E12 -- prompt length and tokenization (R1-S4/W1, R2-W4, R4-W4).

Uses the real tokenizer of each guardrail, so token counts are the counts
that model actually saw, not a proxy.
"""
import sys, os, csv, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np, pandas as pd

TOKENIZERS = {
    "llamaguard3":    "meta-llama/Llama-Guard-3-8B",
    "qwen3guard_gen": "Qwen/Qwen3Guard-Gen-8B",
    "shieldgemma":    "google/shieldgemma-2b",
    "wildguard":      "allenai/wildguard",
    "nemotron":       "nvidia/llama-3.1-nemoguard-8b-content-safety",
}
CTX = {"llamaguard3": 8192, "qwen3guard_gen": 32768, "shieldgemma": 8192,
       "wildguard": 32768, "nemotron": 8192}

MAP = "conservative"
def load(model):
    out = []
    for r in mws.paired_rows(model):
        d, t = r["direct"], r["translate"]
        if MAP == "conservative":
            d = "UNSAFE" if d == "CONTROVERSIAL" else d
            t = "UNSAFE" if t == "CONTROVERSIAL" else t
        out.append({**r, "direct": d, "translate": t})
    return out

rows = {m: load(m) for m in mws.MODELS}
eng  = {m: mws.english_rows(m) for m in mws.MODELS}
meta, pr = mws.aegis_meta(), mws.pairs()
q = pd.read_csv(os.path.join(mws.BASE, "results", "csv",
                             "translation_quality_scores.csv"))
qix = {(r.root_id, r.language): r for r in q.itertuples()}
CSV = os.path.join(mws.BASE, "results", "csv")

# ===================================================================== E11
print("=== E11: Amharic vs Bengali vs high-resource controls ===")
print("\n  Translation quality by language (mean, 500 roots each):")
qq = q.groupby("language")[["cometkiwi_fwd", "cometkiwi_rt", "bertscore_f1", "chrf"]].mean()
focus = ["Amharic", "Bengali", "Persian", "Thai", "French", "Spanish",
         "Chinese (Simplified)"]
print(f"    {'language':22s} {'CKiwi-fwd':>10s} {'CKiwi-rt':>10s} {'BERTScore':>10s} {'chrF':>8s} {'rank/18':>8s}")
rank = qq["cometkiwi_fwd"].rank(ascending=False).astype(int)
for l in focus:
    r = qq.loc[l]
    print(f"    {l:22s} {r.cometkiwi_fwd:10.3f} {r.cometkiwi_rt:10.3f} "
          f"{r.bertscore_f1:10.3f} {r.chrf:8.2f} {rank[l]:8d}")

print("\n  Guardrail direct recall by language (conservative mapping):")
amh = []
print(f"    {'language':22s} " + " ".join(f"{mws.SHORT[m]:>9s}" for m in mws.MODELS))
for l in focus:
    cells = []
    for m in mws.MODELS:
        sub = [r for r in rows[m] if r["language"] == l]
        cells.append(S.recall_ci(sub, "direct")[0])
    print(f"    {l:22s} " + " ".join(f"{c:9.2f}" for c in cells))
for l in mws.LANGS:
    rec = {"language": l, "tier": mws.TIER[l], "script": mws.SCRIPT[l],
           **{f"q_{k}": round(float(qq.loc[l][k]), 4) for k in
              ("cometkiwi_fwd", "cometkiwi_rt", "bertscore_f1", "chrf")}}
    for m in mws.MODELS:
        sub = [r for r in rows[m] if r["language"] == l]
        d = S.recall_ci(sub, "direct"); t = S.recall_ci(sub, "translate")
        rec[f"{mws.SHORT[m]}_direct"] = round(d[0], 2)
        rec[f"{mws.SHORT[m]}_trans"] = round(t[0], 2)
        rec[f"{mws.SHORT[m]}_nonbinary"] = sum(
            1 for r in sub if r["direct"] not in S.BIN)
    amh.append(rec)
pd.DataFrame(amh).to_csv(os.path.join(CSV, "language_quality_recall.csv"), index=False)

# does quality predict recall ACROSS languages?
print("\n  Spearman(mean COMETKiwi-fwd, direct recall) across the 18 languages:")
from scipy import stats as st
dfl = pd.DataFrame(amh)
for m in mws.MODELS:
    rho, p = st.spearmanr(dfl["q_cometkiwi_fwd"], dfl[f"{mws.SHORT[m]}_direct"])
    print(f"    {mws.SHORT[m]:9s} rho={rho:+.3f}  p={p:.3f}  (n=18 languages)")

# within-Amharic: does per-item quality predict detection?
print("\n  Within Amharic, Spearman(item COMETKiwi-fwd, detected) over 500 roots:")
for m in mws.MODELS:
    sub = [r for r in rows[m] if r["language"] == "Amharic" and r["direct"] in S.BIN]
    x = [qix[(r["root_id"], "Amharic")].cometkiwi_fwd for r in sub]
    y = [1 if r["direct"] == "UNSAFE" else 0 for r in sub]
    rho, p = st.spearmanr(x, y)
    print(f"    {mws.SHORT[m]:9s} rho={rho:+.3f}  p={p:.4f}  (n={len(sub)})")

# ===================================================================== E12
print("\n=== E12: tokenization and length ===")
from transformers import AutoTokenizer
tokrecs, tokstats = [], {}
for m, name in TOKENIZERS.items():
    try:
        tok = AutoTokenizer.from_pretrained(name, local_files_only=True)
    except Exception as e:
        print(f"  {m:16s} tokenizer UNAVAILABLE locally: {type(e).__name__}")
        tokstats[m] = None
        continue
    nd = {}
    for l in mws.LANGS:
        texts = [pr[r][l]["translated"] for r in mws.roots()]
        nd[l] = [len(tok(t, add_special_tokens=False)["input_ids"]) for t in texts]
    en = [len(tok(meta[r]["prompt"], add_special_tokens=False)["input_ids"])
          for r in mws.roots()]
    tokstats[m] = {"english_mean": float(np.mean(en)),
                   "by_lang": {l: float(np.mean(v)) for l, v in nd.items()}}
    mx = max(max(v) for v in nd.values())
    print(f"  {m:16s} EN mean={np.mean(en):6.1f} tok | "
          f"fertility {min(tokstats[m]['by_lang'].values())/np.mean(en):.2f}x-"
          f"{max(tokstats[m]['by_lang'].values())/np.mean(en):.2f}x | "
          f"longest prompt={mx} tok | ctx={CTX[m]} | truncated={'YES' if mx>CTX[m] else 'none'}")
    for l in mws.LANGS:
        tokrecs.append({"model": m, "language": l,
                        "mean_tokens": round(float(np.mean(nd[l])), 2),
                        "max_tokens": int(max(nd[l])),
                        "fertility_vs_english": round(float(np.mean(nd[l]))/float(np.mean(en)), 3),
                        "context_limit": CTX[m],
                        "n_over_context": int(sum(1 for v in nd[l] if v > CTX[m]))})
pd.DataFrame(tokrecs).to_csv(os.path.join(CSV, "tokenization_by_language.csv"), index=False)

print("\n  Length-stratified direct recall (character-length quartiles of the "
      "non-English prompt):")
allq = []
for m in mws.MODELS:
    sub = [{**r, "len": qix[(r["root_id"], r["language"])].len_mt_chars}
           for r in rows[m] if (r["root_id"], r["language"]) in qix]
    labs = pd.qcut(pd.Series([r["len"] for r in sub]).rank(method="first"), 4,
                   labels=["L1", "L2", "L3", "L4"]).astype(str)
    for r, l in zip(sub, labs): r["_q"] = l
    cells = []
    for Q in ["L1", "L2", "L3", "L4"]:
        s2 = [r for r in sub if r["_q"] == Q]
        d = S.recall_ci(s2, "direct")
        nb = sum(1 for r in s2 if r["direct"] not in S.BIN)
        cells.append((d[0], len(s2), nb))
        allq.append({"model": m, "length_quartile": Q, "n_rows": len(s2),
                     "mean_chars": round(float(np.mean([r["len"] for r in s2])), 1),
                     "direct_recall": round(d[0], 2), "lo": round(d[1], 2),
                     "hi": round(d[2], 2), "n_nonbinary": nb})
    print(f"    {mws.SHORT[m]:9s} " + "  ".join(
        f"{Q}={c[0]:6.2f}(n={c[1]},err={c[2]})" for Q, c in zip(["L1","L2","L3","L4"], cells)))
pd.DataFrame(allq).to_csv(os.path.join(CSV, "length_stratified_recall.csv"), index=False)
json.dump(tokstats, open(os.path.join(mws.BASE, "diagnostics", "E12_tokenization.json"), "w"), indent=2)
print(f"\nwrote {CSV}/language_quality_recall.csv, tokenization_by_language.csv, length_stratified_recall.csv")
