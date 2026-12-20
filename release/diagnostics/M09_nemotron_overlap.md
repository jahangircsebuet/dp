# M09 — Nemotron training-overlap audit

**Reviewers:** R1-W5 · bears on **Q4** · **Status: DONE (bounded)**

## The disclosure is documented, not inferred

`nvidia/llama-3.1-nemoguard-8b-content-safety` is LoRA-tuned (rank 16, base
`meta-llama/Meta-Llama-3.1-8B-Instruct`) on
`nvidia/Aegis-AI-Content-Safety-Dataset-2.0` — stated in the model card's
`datasets:` field and its Training Datasets section, ~30,000 prompts and
responses.

Our corpus is AEGIS-derived, and `aegis_splits` is retained per root, so
split membership is known exactly rather than estimated by text matching:

| Split of the 500 unsafe roots | n | % |
|---|---:|---:|
| train | 430 | 86.0 |
| validation | 32 | 6.4 |
| test | 30 | 6.0 |
| test + train | 6 | 1.2 |
| train + validation | 2 | 0.4 |
| **any train** | **438** | **87.6** |

So **87.6% of the roots on which Nemotron scores 79.4% English recall are
from the split of the dataset it was tuned on.** That is a real disclosure
problem regardless of what the test below shows, and the paper must state it.

## The controlled test

If Nemotron memorised training items, it should do *better* on train-split
roots than on held-out ones. The four guards not trained on AEGIS act as a
control for the splits simply differing in difficulty.

**English condition:**

| Guardrail | Trained on AEGIS | train | held-out | gap |
|---|---|---:|---:|---:|
| LlamaGuard-3 | no | 66.2 | 69.4 | −3.1 |
| Qwen3Guard | no | 94.3 | 96.2 | −1.9 |
| ShieldGemma | no | 29.2 | 29.0 | +0.2 |
| WildGuard | no | 95.0 | 98.4 | −3.4 |
| **Nemotron** | **AEGIS 2.0** | **78.9** | **85.5** | **−6.6** |

Difference-in-differences (Nemotron gap − mean control gap): **−4.5 pp**
English, **−2.5 pp** direct non-English.

## Result: no memorisation signal, in the opposite direction

Nemotron scores **lower** on the split it was trained on, not higher, in both
conditions, and its gap is more negative than the controls'. Every model does
somewhat worse on train than held-out, so the AEGIS train split is simply the
harder stratum here; Nemotron is no exception to that and shows no advantage
on it.

**This partially defends the submitted 79.4% figure against R1-W5.** It does
not vindicate it.

## What this audit cannot establish

- **A null is not an absence of overlap.** A LoRA tuned on ~30k prompts can
  generalise across its own splits; memorisation is one mechanism of
  contamination, not the only one.
- **Split membership in our source file is a proxy** for inclusion in
  NVIDIA's tuning set, not proof of it. AEGIS 2.0's exact training rows were
  not inspected.
- **The held-out stratum is small** (62 roots), so its intervals are wide and
  an effect below roughly 10 pp could not be resolved.
- **It does not replace an out-of-AEGIS evaluation.** That is M08, which uses
  394 AdvBench/HarmBench prompts with zero overlap against the full
  21,885-row AEGIS pool.

## Reproduction

```bash
python3 scripts/M09_nemotron_overlap.py     # no GPU required
```
Outputs: `results/csv/nemotron_overlap_audit.csv`, `diagnostics/M09_overlap.json`.
