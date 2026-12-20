# H01 — full WildGuard replication · H05 — external multilingual validity

---

# H01: full independent replication

**Reviewers:** R1-W2, R4-W2 · **Status: DONE** · 18,500 rows, 500 roots

The plan's completion criterion was: reproduce the submitted numbers within
their uncertainty, or identify the discrepancy and correct the claim.

| Run | Direct | Back-translated | Δ | Flip rate |
|---|---:|---:|---:|---:|
| submitted (vLLM) | 35.79 [33.59, 38.01] | 84.79 | **−49.08** [−51.12, −47.09] | 50.68% |
| **independent (HF transformers)** | 35.84 [33.68, 38.07] | 84.74 | **−49.02** [−51.04, −47.03] | 50.61% |

**Verdict: REPRODUCED.** The submitted Δ of −49.08 pp sits inside the
independent interval; the flip rate matches to 0.07 pp. Row-level agreement
is **99.72%** (direct) and **99.82%** (back-translated), with disagreements
split almost symmetrically in both directions (13 vs 12, and 10 vs 6) — the
signature of decoding noise, not a systematic backend difference.

Taken with M04 and M05 the WildGuard picture is now complete and it is not
flattering to the submitted *method*, but it is to the submitted *result*:

- the chat-format ablation was **vacuous** (no chat template exists, M04);
- the integration hypothesis it was meant to test is **refuted** when tested
  properly (M05, 99.4–99.8% backend agreement);
- and the headline −49 pp gap **replicates exactly** on an independent
  inference path at full scale (H01).

---

# H05: do the translation effects survive off AEGIS?

**Reviewers:** R1-W5, R4-W3 · **Status: DONE** · 70,920 predictions

Every translation effect in the submitted paper is measured on AEGIS text.
This repeats the Δ measurement on 394 AdvBench/HarmBench prompts with zero
AEGIS overlap, translated into the same 18 languages by the same NLLB
pipeline — so only the source text changes.

| Guardrail | Δ on AEGIS | Δ on non-AEGIS | Shift | Direct recall AEGIS → external |
|---|---:|---:|---:|---|
| LlamaGuard-3 | +1.58 | +2.35 | +0.78 | 58.6 → 90.9 |
| Qwen3Guard | +0.90 | +0.46 | −0.44 | 91.1 → 98.0 |
| ShieldGemma | −7.86 | −7.26 | +0.59 | 18.3 → 24.6 |
| WildGuard | −49.08 | −45.67 | +3.41 | 35.8 → 49.4 |
| **Nemotron** | **−2.23** | **−35.68** | **−33.45** | **65.5 → 53.4** |

**Sign agreement: 5/5.** For four of five guardrails the effect reproduces
closely — the translation effects are properties of the guardrails, not
artifacts of AEGIS text. That is the external-validity result the paper
needs.

## Nemotron is the exception, and it matters for R1-W5

Nemotron's Δ moves from −2.2 pp to **−35.7 pp**, and it is the only
guardrail whose direct non-English recall *falls* off AEGIS (65.5 → 53.4)
while its English recall *rises* (79.7 → 99.4, M08).

Combining the three Nemotron probes gives an answer R1-W5 deserves and that
no single one of them provides:

| Probe | Finding |
|---|---|
| M09 train/held-out split | **No memorisation.** Scores *lower* on the AEGIS train split; DiD −4.5 pp against four control guards. |
| M08 out-of-AEGIS **English** | **Transfers well.** 79.7 → 99.4; every guard improves, Nemotron no more than the rest. |
| **H05 out-of-AEGIS multilingual** | **Does not transfer.** Δ −2.2 → −35.7; EN−direct gap widens from 14.3 pp to ~46 pp. |

So: no contamination signal, but **Nemotron's apparent multilingual
robustness is corpus-specific and must not be generalised.** The submitted
paper's reading of Nemotron as a well-behaved, translation-insensitive guard
holds on AEGIS and fails off it. This is a real qualification that neither
the training-overlap audit nor the English-only external check would have
caught.

Data integrity was verified before reporting: 0 of 14,184 Nemotron rows carry
another model's output format, and 678 rows (4.8%) are unparseable and
excluded from the eligible denominator rather than counted as misses.

## Per-language detail (WildGuard)

The external shift is strongly language-dependent: higher-resource languages
move toward zero (Spanish +17.9, German +17.0, French +16.3) while several
lower-resource ones move further negative (Hindi −14.4, Thai −12.7,
Hebrew −10.9). Arabic is nearly unchanged (+1.9).

## Bounds

The external corpus is **not matched** to AEGIS: it is stylistically
narrower (largely imperative single-sentence requests) and, as M08 showed,
much easier in English for every guardrail. A difference in Δ therefore
confounds corpus difficulty with corpus provenance. What is informative is
the **sign and ordering**, which reproduce for four of five guards — and the
one case where they do not is large enough (33 pp) that difficulty alone is
an implausible explanation.

## Reproduction

```bash
CUDA_VISIBLE_DEVICES=2 python3 scripts/M05_wildguard_independent.py \
    --n-roots 500 --variants A --out predictions/h01_wildguard_full_hf.jsonl
python3 scripts/H01b_analyze_replication.py
CUDA_VISIBLE_DEVICES=2 python3 scripts/H05a_translate_external.py
for g in shieldgemma llamaguard3 qwen3guard_gen wildguard nemotron; do
  bash common/serve.sh <repo> <gmu> <len>; python3 scripts/H05b_run_guards.py $g
done
python3 scripts/H05c_analyze_external_multilingual.py
```
