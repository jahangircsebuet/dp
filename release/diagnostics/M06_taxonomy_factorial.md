# M06 — ShieldGemma taxonomy 2×2 factorial

**Reviewers:** R1-W4, R2-W5 · answers the second half of **Q8** · **Status: DONE**

## The confound

The submitted design ran only the diagonal of a 2×2 and read the difference
as a *breadth* effect:

|  | bare labels | with definitions |
|---|---|---|
| **4 categories** | — never run — | **29.2%** (official ShieldGemma policy) |
| **23 categories** | **24.0%** (official AEGIS labels) | — never run — |

Breadth (4 vs 23) and detail (labels vs definitions) move together, so the
5.2 pp difference cannot be attributed to either.

## Filling the cells

Same 500 original-English roots, same ShieldGemma-2B, same template, same
decoding, same parser. Only the policy block changes.

| Cell | Breadth | Detail | Policy chars | Recall | 95% CI |
|---|---:|---|---:|---:|---|
| C1 official ShieldGemma | 4 | definitions | 668 | 29.20 | [25.20, 33.20] |
| C2 official AEGIS labels | 23 | bare | 536 | 24.00 | [20.40, 27.80] |
| **C3 NEW** | 4 | bare | 70 | **20.60** | [17.00, 24.40] |
| **C4 NEW** | 23 | definitions | 2864 | **31.20** | [27.20, 35.40] |

C1 and C2 reproduce the submitted 29.2 and 24.0 **exactly**, so the setup is
validated against the original run.

## Result: it is detail, not breadth

| Contrast | Effect | McNemar p | Holm-adjusted |
|---|---:|---:|---:|
| breadth at bare detail (23 − 4) | +3.40 pp | 0.149 | **0.298** |
| breadth at definitions (23 − 4) | +2.00 pp | 0.260 | **0.298** |
| **detail at 4 categories (def − bare)** | **+8.60 pp** | 0.00049 | **0.00196** |
| **detail at 23 categories (def − bare)** | **+7.20 pp** | 2.6e-05 | **0.000128** |
| the submitted diagonal | +5.20 pp | 0.0054 | 0.0163 |

Interaction: −1.40 pp (negligible).

**Category breadth does nothing significant at either level of detail.
Definition detail moves recall by 7–9 pp at both levels.** The submitted
taxonomy finding attributes to breadth an effect that is actually driven by
whether the categories are defined.

## Bounds on this experiment

1. **C4's definitions are researcher-written.** NVIDIA publishes the 23 AEGIS
   categories as bare labels only — no official definitions exist in the
   model card or the dataset card. They were authored in the same register
   and comparable per-category length as ShieldGemma's four official ones, so
   that style is held constant, but C4 is a controlled manipulation of our
   own prompt, not a reproduction of a published policy. The exact text is in
   `diagnostics/M06_policies.json`.
2. **Length is confounded with detail by construction.** Adding definitions
   is adding text (70→668 chars at 4 categories, 536→2864 at 23). We cannot
   separate "definitions help" from "a longer policy block helps". The effect
   holds across both a 10× and a 5× length change, which is suggestive but
   not decisive.
3. **Gold-unsafe roots only**, so these are recall contrasts. A policy that
   raises recall may simply raise the UNSAFE rate; whether it also raises
   false positives is an M03 question.

## Reproduction

```bash
MWS_PORT=8931 bash common/serve.sh google/shieldgemma-2b 0.12 4096
MWS_PORT=8931 AGENT_LLM_PORT=8931 python3 scripts/M06_taxonomy_factorial.py
python3 scripts/M06b_analyze_factorial.py
```
2,000 calls, 43 s on one H100 (GPU 2).
