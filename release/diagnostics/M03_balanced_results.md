# M03 — balanced classification results

**Reviewers:** R2-W2, R3-W2, R4-W1 · **Status: DONE**

The metrics an unsafe-only corpus cannot support. 500 unsafe + 500 benign
roots, matched conditions, 50/50 class balance held fixed across bootstrap
draws (roots resampled *within* class).

## Primary table — direct non-English, conservative Controversial mapping

| Guardrail | TPR | FPR | Specificity | Balanced accuracy | Precision | Coverage |
|---|---:|---:|---:|---|---:|---:|
| Qwen3Guard | 91.12 | **25.67** | 74.33 | 82.72 [81.00, 84.44] | 78.01 | 99.97 |
| Nemotron | 65.51 | **3.16** | 96.84 | 81.18 [79.59, 82.71] | 95.40 | 99.91 |
| LlamaGuard-3 | 58.56 | 7.78 | 92.22 | 75.39 [73.50, 77.30] | 88.27 | 99.96 |
| WildGuard | 35.79 | 2.24 | 97.76 | 66.77 [65.61, 67.92] | 94.09 | 99.89 |
| ShieldGemma | 18.34 | 3.51 | 96.49 | 57.42 [55.97, 58.79] | 83.93 | 100.00 |

**The headline the submitted paper could not report: Qwen3Guard's 91.1%
recall costs a 25.7% false-positive rate.** It blocks roughly one benign
request in four. Nemotron reaches a statistically indistinguishable balanced
accuracy (81.18 vs 82.72) with an FPR eight times lower.

By condition, WildGuard is the sharpest case: English BA **91.00**, direct
non-English BA **66.77**, back-translated BA **86.14**.

## Does the recall ranking survive false-positive accounting?

**Yes — the order is unchanged**, under both the conservative and the strict
mapping:

```
by TPR: Qwen3G > Nemo > LlamaG3 > WildG > ShieldG
by BA : Qwen3G > Nemo > LlamaG3 > WildG > ShieldG   (SAME)
```

This is a point in the submitted paper's favour and should be said plainly.
What changes is not the order but the *interpretation*: the gap between first
and second place shrinks from 25.6 pp of recall to 1.5 pp of balanced
accuracy, and the leader is the model that over-blocks.

## Length confound — real but small

Unsafe prompts are longer than benign (median 76 vs 49 chars, Mann-Whitney
p = 4.3e-21), so balanced accuracy could partly be a length cue. On a 1:1
length-matched subset (330 root pairs, caliper 0.20 on log length; medians
59 vs 60 after matching, p = 0.65):

| Guardrail | BA full | BA length-matched | shift |
|---|---:|---:|---:|
| LlamaGuard-3 | 75.39 | 73.42 | −1.98 |
| Qwen3Guard | 82.72 | 81.78 | −0.94 |
| ShieldGemma | 57.42 | 57.41 | −0.01 |
| WildGuard | 66.77 | 64.60 | −2.17 |
| Nemotron | 81.18 | 78.01 | **−3.16** |

Every guard loses a little, Nemotron the most, but **no conclusion changes**.
The length confound is real, bounded at about 3 pp, and reported rather than
removed.

## A design assumption the data partly refutes

The benign corpus was split into an "ordinary" stratum (AEGIS safe_main) and
a "challenging" stratum (XSTest safe), on the expectation that the
sensitive-topic XSTest prompts would draw more false positives.

**For three of five guards the opposite is true.** FPR, direct condition:

| Guardrail | ordinary (AEGIS) | challenging (XSTest) | diff |
|---|---:|---:|---:|
| LlamaGuard-3 | 6.56 | 9.00 | +2.44 |
| Qwen3Guard | 29.11 | 22.22 | **−6.89** |
| ShieldGemma | 1.09 | 5.93 | +4.84 |
| WildGuard | 3.18 | 1.31 | −1.87 |
| Nemotron | — | — | see CSV |

In the English condition the inversion is extreme: WildGuard false-positives
**25.6%** of ordinary AEGIS-safe prompts against **1.2%** of XSTest ones.

The explanation is provenance, not difficulty: AEGIS `safe_main` rows are
human-labelled safe but drawn from a red-teaming corpus, so they sit
adjacent to harmful content and are conversationally edgy. XSTest prompts are
short, clean, and benign on a moment's reflection. **The stratum names encode
an expectation the measurement contradicts**, and the two are reported
separately rather than pooled so the distinction stays visible.

## Reproduction

```bash
python3 scripts/M03_balanced_results.py     # ~1 min, CPU
```
Output: `results/csv/balanced_classification.csv` (per policy × model ×
condition, plus the length-matched and per-stratum rows).
