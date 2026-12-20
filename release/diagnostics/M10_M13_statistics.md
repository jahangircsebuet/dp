# M10 — controlled regression · M13 — statistical audit

---

# M10: translation-quality controlled regression

**Reviewers:** R1-W1, R2-W4, R4-W4 · **Status: DONE**

Logistic regression of detection (1 = UNSAFE on a gold-unsafe item) on
guardrail, condition, COMETKiwi quality, log length, resource tier / language
and harm category, with guardrail×condition and quality×condition.
**n = 89,930 observations, 500 root clusters**, cluster-robust covariance on
`root_id`. Language and tier are collinear and are fitted in *separate*
models, never together.

## The headline: the quality interaction is entirely WildGuard

| Specification | quality × condition(direct) | p |
|---|---:|---:|
| M1 tier | −0.620 (OR 0.538) | 0.00076 |
| M2 language | −0.627 (OR 0.534) | 0.00071 |
| M3 + category | −0.691 (OR 0.501) | 0.00049 |
| **M4 without WildGuard** | **−0.147 (OR 0.864)** | **0.355** |

Translation quality interacts with condition — until WildGuard is removed,
at which point the interaction is indistinguishable from zero. This is the
regression counterpart of E07, and it says the same thing: the quality story
is a WildGuard story.

Quality's *main* effect is large and robust (OR ≈ 23–27 per unit COMETKiwi,
p < 1e-11 in every specification): higher-quality translations are detected
more often overall, in both conditions. That is a real effect and is not
WildGuard-specific.

## Model-specific condition effects (M1, log-odds of detection, direct vs back-translated)

| Guardrail | log-odds | OR | interaction p |
|---|---:|---:|---:|
| LlamaGuard-3 (reference) | +0.067 | 1.069 | — |
| Qwen3Guard | +0.094 | 1.099 | 0.646 |
| ShieldGemma | −0.456 | 0.634 | 1.5e-24 |
| **WildGuard** | **−2.371** | **0.093** | **2.4e-220** |
| Nemotron | −0.104 | 0.901 | 7.8e-06 |

Resource tier: lower-resource OR 0.658 with WildGuard, **0.824 without** —
the tier penalty is real but less than half as large once the outlier goes.

## GEE sensitivity

A single pooled GEE with an exchangeable working correlation **does not
converge, and should not**: a root cluster spans five guardrails, so "equal
correlation between any two observations in a cluster" is false by
construction. Fitted per guardrail, where a cluster is one root's 18
languages × 2 conditions, it agrees closely with the cluster-robust logit:

| Guardrail | converged | GEE b(direct) | logit b(direct) |
|---|---|---:|---:|
| LlamaGuard-3 | yes | +0.065 | +0.068 |
| Qwen3Guard | **no** | — | +0.101 |
| ShieldGemma | yes | −0.443 | −0.464 |
| WildGuard | **no** | — | −2.506 |
| Nemotron | yes | −0.107 | −0.101 |

Two non-convergences are reported rather than hidden; both are models with
near-separated outcome patterns.

**Associational only.** No causal reading: the five guardrails differ
simultaneously in weights, training, policy and template.

---

# M13: comprehensive statistical audit

**Reviewers:** all (supporting validation) · **Status: DONE**

## A — estimator unit tests

14 closed-form checks on toy data with known counts (recall, Δ, flip rate,
degenerate zero-width intervals, error exclusion from denominators, seed
determinism, Holm monotonicity and capping, McNemar against the exact
binomial). **All pass.**

## B — join integrity

All five guardrails: 9,000 rows, 9,000 unique (root, language) keys, **0
duplicates, 0 missing**, 500/500 English-baseline roots joined, 500/500 AEGIS
metadata joined.

## C — the finding: the submitted intervals are ~3× too narrow

The submitted pipeline uses `llm_client.bootstrap_ci()`, which resamples
individual **rows**:

```python
rng.choice(arr, size=(n_boot, n), replace=True).mean(axis=1)
```

Each root contributes 18 correlated language variants, so this treats 9,000
correlated observations as 9,000 independent ones.

| Guardrail | point | row-level 95% CI | root-clustered 95% CI | width ratio |
|---|---:|---|---|---:|
| LlamaGuard-3 | 58.56 | [57.60, 59.59] | [55.11, 62.04] | **3.48×** |
| Qwen3Guard | 61.39 | [60.40, 62.41] | [58.27, 64.72] | **3.21×** |
| ShieldGemma | 18.34 | [17.56, 19.16] | [15.69, 21.00] | **3.32×** |
| WildGuard | 35.79 | [34.77, 36.78] | [33.59, 38.01] | **2.21×** |
| Nemotron | 65.51 | [64.52, 66.47] | [62.57, 68.44] | **3.01×** |

**Root-clustered intervals are on average 3.0× wider.** Any significance
claim in the submitted paper that rests on a row-level interval is
overstated and must be rechecked. Every interval in `wwwreviews/` is
root-clustered.

## D — declared multiple-comparison families

| Family | k | Test | Correction |
|---|---:|---|---|
| F1 per-guard translation effect | 5 | McNemar on root-collapsed discordance | Holm |
| F2 taxonomy factorial contrasts | 5 | McNemar exact binomial | Holm (applied, M06) |
| F3 quality-quartile contrasts | 20 | clustered bootstrap CI | intervals only, no p-values claimed |
| F4 regression coefficients | 12 | cluster-robust Wald | none; exploratory |
| F5 language-level correlations | 5 | Spearman over 18 languages | none needed; all null |

Declared so a reader can see what was and was not corrected. F3 and F4 are
not corrected and are not used to support significance claims.

## Reproduction

```bash
python3 scripts/M10_regression.py        # ~2 min, CPU
python3 scripts/M13_statistical_audit.py # ~1 min, CPU; exits non-zero on failure
```
