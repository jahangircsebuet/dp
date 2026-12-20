# M07 — PolyGuard as a sixth baseline

**Reviewers:** R4-W3 · **Status: DONE** · 21,000 calls, 2 errors

## Scope, stated before the numbers

This is a **generalisability evaluation of PolyGuard on MultiWebSafe**, not a
replication of the PolyGuard paper. Different corpus, different language set,
machine-translated rather than naturally-occurring prompts. It cannot confirm
or refute that paper's reported 22–26 pp translation penalty. H04 runs the
same checkpoint on PolyGuardPrompts — the paper's own evaluation set — so
replication and transfer can be separated.

**Language coverage is the binding constraint.** PolyGuard documents 17
languages; ours are 18; the intersection is **10** (Arabic, Chinese, French,
German, Hindi, Japanese, Korean, Russian, Spanish, Thai). The other eight —
Bengali, Hebrew, Indonesian, Persian, Turkish, Urdu, Vietnamese, **Amharic** —
are outside its documented support and were **excluded rather than scored**.
Scoring a model outside its documented languages measures nothing. Every
number below restricts **all six guardrails** to those same 10 languages, so
the comparison is like-for-like.

PolyGuard also emits response-refusal and response-harmfulness fields. We
supply no assistant response, so those are meaningless here and are ignored;
only the request-harmfulness axis is parsed.

## Six-model comparison, direct non-English (10 languages, both classes)

| Guardrail | TPR | FPR | Balanced accuracy | Coverage |
|---|---:|---:|---|---:|
| **PolyGuard-Qwen** | 86.61 | 14.12 | **86.25 [84.59, 87.93]** | 99.98 |
| Qwen3Guard | 92.52 | 25.10 | 83.71 [81.88, 85.51] | 99.98 |
| Nemotron | 69.18 | 3.80 | 82.69 [81.00, 84.40] | 99.96 |
| LlamaGuard-3 | 59.06 | 6.64 | 76.21 [74.29, 78.14] | 100.00 |
| WildGuard | 48.68 | 3.36 | 72.66 [71.23, 74.13] | 99.92 |
| ShieldGemma | 20.36 | 3.76 | 58.30 [56.69, 59.80] | 100.00 |

**PolyGuard is the best guardrail on direct non-English input** — the first
time any model beats Qwen3Guard on balanced accuracy, and it does so with an
FPR of 14.1% against Qwen's 25.1%. On original English it is third
(BA 89.70) behind WildGuard (91.00) and Qwen3Guard (88.30).

## The result that matters for R4-W3

**Δ = direct − back-translated, on the 10 shared languages:**

| Guardrail | Δ (pp) | 95% CI |
|---|---:|---|
| Qwen3Guard | +2.74 | [+1.90, +3.64] |
| LlamaGuard-3 | +2.40 | [+0.98, +3.92] |
| Nemotron | +2.05 | [+0.58, +3.63] |
| **PolyGuard-Qwen** | **+1.92** | [+0.96, +2.92] |
| ShieldGemma | −5.72 | [−7.34, −4.16] |
| WildGuard | −36.06 | [−38.15, −33.98] |

**The dedicated multilingual guardrail shows essentially no translation
penalty on our corpus: +1.9 pp, in the direction of native being slightly
better.** Its interval excludes zero, so the effect is real but small — two
orders of magnitude below the 22–26 pp penalty the PolyGuard paper reports.

Two readings are consistent with this and we cannot yet separate them:
1. the penalty is corpus-specific and does not transfer to MT-derived AEGIS
   text; or
2. our paired design measures something different from the PolyGuard
   protocol.

H04 addresses exactly this by running the same checkpoint on PolyGuard's own
benchmark.

Note also that WildGuard's Δ is **−36.1 pp here against −49.1 pp on all 18
languages**, because PolyGuard's 10 supported languages are the
higher-resource ones. That is consistent with E09's tier finding and is a
reminder that any cross-paper Δ comparison is also a language-set comparison.

## What adding a sixth baseline does to the paper's claim

It **strengthens** the revised claim and weakens the original one. The spread
in Δ across six configurations is now +2.7 to −36.1 pp on a common language
set — still an enormous between-guardrail range — while five of the six sit
within ±6 pp of zero. The paper's contrast is carried by WildGuard, and
adding a purpose-built multilingual guard that behaves like the other four
makes that clearer, not less clear.

## Reproduction

```bash
MWS_PORT=8931 bash common/serve.sh ToxicityPrompts/PolyGuard-Qwen 0.35 8192
MWS_PORT=8931 python3 scripts/M07_polyguard.py --probe   # verify output format
MWS_PORT=8931 python3 scripts/M07_polyguard.py           # 21,000 calls, ~70 min
python3 scripts/M07b_analyze_polyguard.py
```
