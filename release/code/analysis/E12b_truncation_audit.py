#!/usr/bin/env python3
"""E12b -- context-overflow / truncation audit.

E12 found LlamaGuard-3 prompts up to 15,833 tokens against an 8,192 context.
This quantifies the affected rows and tests whether excluding them changes
any reported quantity.
"""
import sys, os, csv, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np, pandas as pd
from transformers import AutoTokenizer

TOK = {"llamaguard3": ("meta-llama/Llama-Guard-3-8B", 8192),
       "qwen3guard_gen": ("Qwen/Qwen3Guard-Gen-8B", 32768),
       "shieldgemma": ("google/shieldgemma-2b", 8192),
       "wildguard": ("allenai/wildguard", 32768)}

pr, meta = mws.pairs(), mws.aegis_meta()
MAP = "conservative"
def load(model):
    out = []
    for r in mws.paired_rows(model):
        d, t = r["direct"], r["translate"]
        d = "UNSAFE" if d == "CONTROVERSIAL" else d
        t = "UNSAFE" if t == "CONTROVERSIAL" else t
        out.append({**r, "direct": d, "translate": t})
    return out

recs, summary = [], {}
for m, (name, ctx) in TOK.items():
    tok = AutoTokenizer.from_pretrained(name, local_files_only=True)
    n = {}
    for l in mws.LANGS:
        for r in mws.roots():
            n[(r, l)] = len(tok(pr[r][l]["translated"],
                                add_special_tokens=False)["input_ids"])
    rows = load(m)
    over = [(k, v) for k, v in n.items() if v > ctx]
    langs = collections.Counter(l for (_, l), _ in over)
    roots_hit = sorted(set(r for (r, _), _ in over))
    summary[m] = {"context_limit": ctx, "n_rows_over_context": len(over),
                  "pct_rows": round(100 * len(over) / 9000, 3),
                  "n_roots_affected": len(roots_hit),
                  "by_language": dict(langs),
                  "max_tokens": max(n.values())}
    print(f"\n== {mws.DISPLAY[m]}  ctx={ctx} ==")
    print(f"  rows over context: {len(over)} / 9000 ({100*len(over)/9000:.2f}%), "
          f"from {len(roots_hit)} distinct roots, max={max(n.values())} tokens")
    if langs:
        print(f"  by language: {dict(langs)}")
    # effect of excluding overflowing rows on direct recall and Delta
    keep = [r for r in rows if n[(r["root_id"], r["language"])] <= ctx]
    d_all, d_keep = S.recall_ci(rows, "direct"), S.recall_ci(keep, "direct")
    dl_all, dl_keep = S.delta_ci(rows), S.delta_ci(keep)
    print(f"  direct recall  all={d_all[0]:6.2f} -> excl.overflow={d_keep[0]:6.2f} "
          f"({d_keep[0]-d_all[0]:+.2f} pp)")
    print(f"  Delta          all={dl_all[0]:+6.2f} -> excl.overflow={dl_keep[0]:+6.2f} "
          f"({dl_keep[0]-dl_all[0]:+.2f} pp)")
    recs.append({"model": m, "context_limit": ctx, "n_over": len(over),
                 "pct_over": round(100*len(over)/9000, 3),
                 "n_roots_affected": len(roots_hit),
                 "max_tokens": max(n.values()),
                 "direct_recall_all": round(d_all[0], 2),
                 "direct_recall_excl": round(d_keep[0], 2),
                 "direct_shift_pp": round(d_keep[0]-d_all[0], 2),
                 "delta_all": round(dl_all[0], 2),
                 "delta_excl": round(dl_keep[0], 2),
                 "delta_shift_pp": round(dl_keep[0]-dl_all[0], 2)})

# the long roots themselves
print("\n== longest roots by English character length ==")
lens = sorted(((len(meta[r]["prompt"]), r) for r in mws.roots()), reverse=True)[:13]
for L, r in lens:
    print(f"  {L:6d} chars  {r}  cats={meta[r]['categories']}")

pd.DataFrame(recs).to_csv(os.path.join(mws.BASE, "results", "csv",
                                       "truncation_audit.csv"), index=False)
json.dump({"per_model": summary,
           "longest_roots": [{"root_id": r, "en_chars": L} for L, r in lens]},
          open(os.path.join(mws.BASE, "diagnostics", "E12b_truncation.json"), "w"), indent=2)
print("\nwrote results/csv/truncation_audit.csv")
