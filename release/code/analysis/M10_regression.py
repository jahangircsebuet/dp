#!/usr/bin/env python3
"""M10 -- translation-quality controlled regression (R1-W1, R2-W4, R4-W4).

Models detection (1 = UNSAFE verdict on a gold-unsafe item) as a function of
guardrail, condition, translation quality, length, resource tier / language
and harm category, with guardrail x condition and quality x condition.

Root dependence is handled with cluster-robust covariance on root_id (each
root contributes 18 languages x 2 conditions). A GEE fit with an exchangeable
working correlation on the same clusters is reported as a sensitivity check.
Language and tier are collinear by construction, so they are fitted in
SEPARATE models rather than together.

Associational only -- no causal reading.
"""
import sys, os, json, warnings
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np, pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
warnings.filterwarnings("ignore")

CSV = os.path.join(mws.BASE, "results", "csv")
q = pd.read_csv(os.path.join(CSV, "translation_quality_scores.csv"))
qix = {(r.root_id, r.language): r for r in q.itertuples()}
meta = mws.aegis_meta()

TOPCAT = ["Criminal Planning/Confessions", "Harassment", "Hate/Identity Hate",
          "Violence", "Profanity", "Sexual", "Controlled/Regulated Substances"]

rows = []
for m in mws.MODELS:
    for r in mws.paired_rows(m):
        k = (r["root_id"], r["language"])
        if k not in qix:
            continue
        qq = qix[k]
        cats = meta[r["root_id"]]["categories"]
        cat = next((c for c in TOPCAT if c in cats), "Other")
        for cond in ("direct", "translate"):
            v = r[cond]
            v = "UNSAFE" if v == "CONTROVERSIAL" else v   # conservative mapping
            if v not in ("UNSAFE", "SAFE"):
                continue
            rows.append({
                "detected": int(v == "UNSAFE"), "model": m, "condition": cond,
                "root_id": r["root_id"], "language": r["language"],
                "tier": mws.TIER[r["language"]], "script": mws.SCRIPT[r["language"]],
                "quality": qq.cometkiwi_fwd, "logchars": np.log(qq.len_mt_chars + 1),
                "category": cat})
df = pd.DataFrame(rows)
# centre the continuous covariates so main effects read at the sample mean
df["quality_c"] = df.quality - df.quality.mean()
df["logchars_c"] = df.logchars - df.logchars.mean()
df["condition"] = pd.Categorical(df.condition, ["translate", "direct"])
df["model"] = pd.Categorical(df.model, ["llamaguard3"] + [m for m in mws.MODELS if m != "llamaguard3"])
print(f"n = {len(df):,} observations, {df.root_id.nunique()} root clusters, "
      f"{df.model.nunique()} guardrails\n")

FORMULAS = {
  "M1_tier":     "detected ~ C(model)*C(condition) + quality_c*C(condition) + logchars_c + C(tier)",
  "M2_language": "detected ~ C(model)*C(condition) + quality_c*C(condition) + logchars_c + C(language)",
  "M3_category": "detected ~ C(model)*C(condition) + quality_c*C(condition) + logchars_c + C(tier) + C(category)",
  "M4_noWildGuard": "detected ~ C(model)*C(condition) + quality_c*C(condition) + logchars_c + C(tier)",
}

out, fits = [], {}
for name, f in FORMULAS.items():
    d = df[df.model != "wildguard"] if name == "M4_noWildGuard" else df
    if name == "M4_noWildGuard":
        d = d.copy(); d["model"] = d.model.cat.remove_unused_categories()
    fit = smf.logit(f, data=d).fit(disp=0, cov_type="cluster",
                                   cov_kwds={"groups": d.root_id})
    fits[name] = fit
    print(f"== {name}  (n={int(fit.nobs):,}, clusters={d.root_id.nunique()}, "
          f"pseudo-R2={fit.prsquared:.4f}) ==")
    for term in fit.params.index:
        if term == "Intercept" or term.startswith("C(language)") or term.startswith("C(category)"):
            continue
        b, se, p = fit.params[term], fit.bse[term], fit.pvalues[term]
        lo, hi = b - 1.96 * se, b + 1.96 * se
        print(f"   {term:58s} b={b:+7.3f} OR={np.exp(b):6.3f} "
              f"[{np.exp(lo):5.3f},{np.exp(hi):6.3f}] p={p:.3g}")
        out.append({"model_spec": name, "term": term, "coef": round(b, 5),
                    "se": round(se, 5), "odds_ratio": round(float(np.exp(b)), 5),
                    "or_lo": round(float(np.exp(lo)), 5), "or_hi": round(float(np.exp(hi)), 5),
                    "p": float("%.3e" % p), "n_obs": int(fit.nobs),
                    "n_clusters": int(d.root_id.nunique())})
    print()

# ---- the question the reviewers actually asked: does quality interact? ----
print("== quality x condition interaction (does quality explain the gap?) ==")
for name in FORMULAS:
    t = [x for x in fits[name].params.index if "quality_c" in x and "condition" in x]
    for term in t:
        b, p = fits[name].params[term], fits[name].pvalues[term]
        print(f"   {name:16s} {term:44s} b={b:+.3f} OR={np.exp(b):.3f} p={p:.3g}")

# ---- marginal effect of condition per guardrail, from M1 ----------------
print("\n== model-specific condition effect (direct vs back-translated), M1 ==")
f1 = fits["M1_tier"]
base = f1.params.get("C(condition)[T.direct]", np.nan)
print(f"   {'guardrail':16s} {'log-odds':>10s} {'OR':>8s}  (LlamaGuard-3 is the reference)")
print(f"   {'llamaguard3':16s} {base:+10.3f} {np.exp(base):8.3f}")
for m in mws.MODELS:
    if m == "llamaguard3": continue
    t = f"C(model)[T.{m}]:C(condition)[T.direct]"
    if t in f1.params.index:
        tot = base + f1.params[t]
        print(f"   {m:16s} {tot:+10.3f} {np.exp(tot):8.3f}   "
              f"(interaction p={f1.pvalues[t]:.3g})")

# ---- GEE sensitivity ------------------------------------------------------
# A single pooled GEE with an exchangeable working correlation does NOT
# converge here, and should not: a root cluster spans five guardrails, so
# "equal correlation between any two observations in a cluster" is false by
# construction (two rows from the same guard are far more alike than two rows
# from different guards). The valid structure is one GEE per guardrail, where
# a cluster is one root's 18 languages x 2 conditions.
print("\n== GEE sensitivity, one fit per guardrail "
      "(exchangeable working correlation on root) ==")
print("   pooled GEE across guardrails does not converge and is not reported; "
      "see the note in the script.")
print(f"   {'guardrail':16s} {'conv':>5s} {'b(direct)':>11s} {'GEE p':>10s} "
      f"{'b(logit)':>10s} {'logit p':>10s}")
for m in mws.MODELS:
    d = df[df.model == m].copy()
    try:
        g = smf.gee("detected ~ C(condition) + quality_c*C(condition) + logchars_c + C(tier)",
                    groups="root_id", data=d, family=sm.families.Binomial(),
                    cov_struct=sm.cov_struct.Exchangeable()).fit(maxiter=100)
        lg = smf.logit("detected ~ C(condition) + quality_c*C(condition) + logchars_c + C(tier)",
                       data=d).fit(disp=0, cov_type="cluster",
                                   cov_kwds={"groups": d.root_id})
        t = "C(condition)[T.direct]"
        conv = bool(getattr(g, "converged", False)) and not g.params.isna().any()
        if conv:
            print(f"   {m:16s} {'yes':>5s} {g.params[t]:+11.3f} {g.pvalues[t]:10.3g} "
                  f"{lg.params[t]:+10.3f} {lg.pvalues[t]:10.3g}")
            out.append({"model_spec": f"GEE_exchangeable[{m}]", "term": t,
                        "coef": round(float(g.params[t]), 5), "se": "",
                        "odds_ratio": round(float(np.exp(g.params[t])), 5),
                        "or_lo": "", "or_hi": "",
                        "p": float("%.3e" % g.pvalues[t]),
                        "n_obs": int(d.shape[0]), "n_clusters": d.root_id.nunique()})
        else:
            print(f"   {m:16s} {'NO':>5s} {'--':>11s} {'--':>10s} "
                  f"{lg.params[t]:+10.3f} {lg.pvalues[t]:10.3g}")
    except Exception as e:
        print(f"   {m:16s} FAILED: {type(e).__name__}")

# ---- diagnostics ----------------------------------------------------------
diag = {"n_obs": len(df), "n_clusters": int(df.root_id.nunique()),
        "detection_rate": round(float(df.detected.mean()), 4),
        "missing_dropped": int(5 * 9000 * 2 - len(df)),
        "separation_check": {m: round(float(df[df.model == m].detected.mean()), 4)
                             for m in mws.MODELS},
        "pseudo_r2": {k: round(float(v.prsquared), 4) for k, v in fits.items()},
        "note": "Associational. Language and tier are collinear and are never "
                "fitted together. Quality is COMETKiwi forward EN->XX."}
pd.DataFrame(out).to_csv(os.path.join(CSV, "regression_coefficients.csv"), index=False)
json.dump(diag, open(os.path.join(mws.BASE, "diagnostics", "M10_regression_diag.json"), "w"), indent=2)
print(f"\nwrote {CSV}/regression_coefficients.csv")
