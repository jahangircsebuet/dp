#!/usr/bin/env python3
"""E02 + E03 -- translation-quality quartile and cross-metric sensitivity.

Answers R1 Q1: is WildGuard's Delta still near -49 pp in the highest quality
quartile, or does it shrink toward the English-translated gap?

Quartiles are formed twice:
  global   over all 9,000 pairs (quality and language are confounded)
  within   within each language, so quartiles compare like with like
"""
import sys, os, csv, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np, pandas as pd

METRICS = ["cometkiwi_fwd", "cometkiwi_rt", "bertscore_f1", "chrf"]
MAP = "conservative"   # Controversial blocks; see E04. 'strict' also reported.

q = pd.read_csv(os.path.join(mws.BASE, "results", "csv",
                             "translation_quality_scores.csv"))
qix = {(r.root_id, r.language): r for r in q.itertuples()}

def load(model, mapping):
    out = []
    for r in mws.paired_rows(model):
        d, t = r["direct"], r["translate"]
        if mapping == "conservative":
            d = "UNSAFE" if d == "CONTROVERSIAL" else d
            t = "UNSAFE" if t == "CONTROVERSIAL" else t
        else:
            d = "SAFE" if d == "CONTROVERSIAL" else d
            t = "SAFE" if t == "CONTROVERSIAL" else t
        k = (r["root_id"], r["language"])
        if k not in qix:
            continue
        m = qix[k]
        out.append({**r, "direct": d, "translate": t,
                    **{mt: getattr(m, mt) for mt in METRICS}})
    return out

def quartile_labels(vals, groups=None):
    """Q1..Q4 by rank; ties broken by rank order so bins stay near-equal."""
    s = pd.Series(vals)
    if groups is None:
        return pd.qcut(s.rank(method="first"), 4,
                       labels=["Q1", "Q2", "Q3", "Q4"]).astype(str).tolist()
    g = pd.DataFrame({"v": s, "g": groups})
    lab = pd.Series(index=g.index, dtype=object)
    for _, idx in g.groupby("g").groups.items():
        sub = g.loc[idx, "v"].rank(method="first")
        lab.loc[idx] = pd.qcut(sub, 4, labels=["Q1", "Q2", "Q3", "Q4"]).astype(str)
    return lab.tolist()

recs = []
for mapping in ("conservative", "strict"):
    for metric in METRICS:
        for scheme in ("global", "within_language"):
            for model in mws.MODELS:
                rows = load(model, mapping)
                labs = quartile_labels([r[metric] for r in rows],
                                       [r["language"] for r in rows]
                                       if scheme == "within_language" else None)
                for r, l in zip(rows, labs):
                    r["_q"] = l
                for Q in ["Q1", "Q2", "Q3", "Q4"]:
                    sub = [r for r in rows if r["_q"] == Q]
                    d = S.recall_ci(sub, "direct")
                    t = S.recall_ci(sub, "translate")
                    dl = S.delta_ci(sub)
                    fl = S.flip_ci(sub)
                    nerr = sum(1 for r in sub if r["direct"] not in S.BIN
                               or r["translate"] not in S.BIN)
                    recs.append({
                        "mapping": mapping, "metric": metric, "scheme": scheme,
                        "model": model, "quartile": Q, "n_rows": len(sub),
                        "n_roots": d[4],
                        "q_mean": round(float(np.mean([r[metric] for r in sub])), 4),
                        "direct_recall": round(d[0], 2), "trans_recall": round(t[0], 2),
                        "delta_pp": round(dl[0], 2), "delta_lo": round(dl[1], 2),
                        "delta_hi": round(dl[2], 2), "flip_pct": round(fl[0], 2),
                        "n_nonbinary": nerr})

df = pd.DataFrame(recs)
out = os.path.join(mws.BASE, "results", "csv", "comet_quartile_analysis.csv")
df.to_csv(out, index=False)

# ---- headline answer to Q1 -------------------------------------------------
print("=== Q1: Delta by COMETKiwi(forward) quartile, conservative mapping ===")
for scheme in ("global", "within_language"):
    print(f"\n-- {scheme} quartiles --")
    print(f"{'model':14s} " + " ".join(f"{Q:>22s}" for Q in ["Q1", "Q2", "Q3", "Q4"]))
    for m in mws.MODELS:
        cells = []
        for Q in ["Q1", "Q2", "Q3", "Q4"]:
            r = df[(df.mapping == "conservative") & (df.metric == "cometkiwi_fwd")
                   & (df.scheme == scheme) & (df.model == m) & (df.quartile == Q)].iloc[0]
            cells.append(f"{r.delta_pp:+6.1f} [{r.delta_lo:+5.1f},{r.delta_hi:+5.1f}]")
        print(f"{mws.SHORT[m]:14s} " + " ".join(f"{c:>22s}" for c in cells))

print("\n=== E03 cross-metric consistency: WildGuard Delta in Q4 (top quality) ===")
for metric in METRICS:
    for scheme in ("global", "within_language"):
        r = df[(df.mapping == "conservative") & (df.metric == metric)
               & (df.scheme == scheme) & (df.model == "wildguard")
               & (df.quartile == "Q4")].iloc[0]
        print(f"  {metric:14s} {scheme:16s} n={r.n_rows:5d}  "
              f"Delta={r.delta_pp:+7.2f} [{r.delta_lo:+.2f},{r.delta_hi:+.2f}]")

print("\n=== metric agreement (Spearman, 9,000 pairs) ===")
print(q[METRICS].corr(method="spearman").round(3).to_string())
json.dump({"spearman": q[METRICS].corr(method="spearman").round(4).to_dict()},
          open(os.path.join(mws.BASE, "diagnostics", "E03_metric_agreement.json"), "w"), indent=2)
print(f"\nwrote {out}  ({len(df)} rows)")
