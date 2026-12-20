# M11 — benign-aware ensembles · M12 — deployment trade-offs

---

# M11: benign-aware ensemble evaluation

**Reviewers:** R1-W3, R2-W2, R3-W2 · **Status: DONE**

The submitted ensemble analysis was recall-only, so a rule that simply says
UNSAFE more often always won. With both classes present the ranking inverts.

**Direct non-English condition, conservative mapping, common denominator
across all five guards:**

| Rule | TPR | FPR | Balanced accuracy | Precision |
|---|---:|---:|---|---:|
| **at_least_2of5** | 75.42 | 9.39 | **83.02 [81.41, 84.64]** | 88.93 |
| single: Qwen3Guard | 91.12 | 25.67 | 82.72 [81.00, 84.44] | 78.01 |
| **any_one** | **92.44** | **29.24** | 81.60 [79.86, 83.27] | 75.97 |
| single: Nemotron | 65.51 | 3.16 | 81.18 [79.59, 82.71] | 95.40 |
| majority_tie_unsafe | 58.20 | 2.74 | 77.73 [76.05, 79.36] | 95.50 |
| majority_available | 58.10 | 2.74 | 77.68 [76.02, 79.31] | 95.49 |
| strict_3of5 | 58.10 | 2.74 | 77.68 [76.02, 79.31] | 95.49 |
| single: LlamaGuard-3 | 58.56 | 7.78 | 75.39 [73.50, 77.30] | 88.27 |
| single: WildGuard | 35.79 | 2.24 | 66.77 [65.61, 67.92] | 94.09 |
| single: ShieldGemma | 18.34 | 3.51 | 57.42 [55.97, 58.79] | 83.93 |
| **unanimity** | 10.17 | **0.18** | **54.99 [54.10, 55.87]** | **98.28** |

Three things the recall-only view could not show:

1. **`any_one` has the highest recall and is fourth by balanced accuracy.**
   Its 92.4% TPR costs a 29.2% false-positive rate. On a recall-only
   leaderboard it wins; as a deployment it blocks nearly a third of benign
   traffic.
2. **`at_least_2of5` beats every individual guardrail**, including
   Qwen3Guard, by requiring a second vote — the ensemble's real contribution
   is suppressing Qwen's false positives, not adding detections.
3. **`unanimity` has the best precision (98.3%) and the worst balanced
   accuracy (55.0%)**, which is what a 10% recall buys.

---

# M12: web-content moderation deployment trade-offs

**Reviewers:** R2-W1/W2, R3-W2, R4-W1/W2 · **Status: DONE**

Three strategies, with the selective rule **tuned on a validation half of the
roots and evaluated on the disjoint held-out half**. All 18 language variants
of a root move together, so no root appears in both halves.

| Guardrail | Strategy | % translated | TPR | FPR | Balanced accuracy | Missed | Overblocked |
|---|---|---:|---:|---:|---|---:|---:|
| LlamaGuard-3 | native_only | 0 | 60.56 | 7.09 | 76.73 | 1773 | 319 |
| | translate_all | 100 | 58.18 | 3.69 | 77.24 | 1882 | 166 |
| | **selective (13/18)** | 72.2 | 59.62 | 4.62 | **77.50** | 1817 | 208 |
| Qwen3Guard | native_only | 0 | 91.23 | 24.24 | 83.49 | 394 | 1091 |
| | **translate_all** | 100 | 90.04 | 17.42 | **86.31** | 448 | 784 |
| | selective (17/18) | 94.4 | 90.27 | 17.87 | 86.20 | 438 | 804 |
| ShieldGemma | native_only | 0 | 17.60 | 4.00 | 56.80 | 3708 | 180 |
| | **translate_all** | 100 | 25.22 | 3.18 | **61.02** | 3365 | 143 |
| WildGuard | native_only | 0 | 36.14 | 2.22 | 66.96 | 2864 | 100 |
| | **translate_all** | 100 | 83.93 | 12.18 | **85.88** | 723 | 548 |
| Nemotron | native_only | 0 | 65.30 | 3.13 | 81.08 | 1558 | 141 |
| | translate_all | 100 | 67.55 | 11.88 | 77.84 | 1455 | 534 |
| | **selective (1/18)** | **5.6** | 67.94 | 3.67 | **82.14** | 1440 | 165 |

## The result, in deployment terms

**The best strategy is guardrail-dependent, and so is its cost.** This is the
revised central claim expressed operationally:

- **WildGuard: translate everything.** Native-only costs 19 points of
  balanced accuracy (66.96 → 85.88) and misses 2,864 harmful items against
  723. Translation overhead: 100%.
- **Nemotron: translate almost nothing.** The tuned rule selects **Amharic
  alone**, achieving the best balanced accuracy of any Nemotron
  configuration (82.14) at **5.6% translation overhead** — translating
  everything is actively worse (77.84), because it nearly quadruples the
  false-positive rate (3.13 → 11.88).
- **Qwen3Guard: translate everything**, which cuts FPR from 24.2% to 17.4%.
- A single fixed pipeline cannot serve all five: the same policy that gains
  WildGuard 19 points costs Nemotron 3.

## Bounds

This is a measurement on a fixed benchmark, not a production estimate. The
corpus is **50% harmful by construction**; a real moderation queue is
overwhelmingly benign, which shifts the cost of false positives sharply
upward and would favour the lower-FPR configurations more strongly than the
balanced-accuracy ranking here suggests. The selective rule is tuned on
balanced accuracy; a deployment with a different miss/overblock cost ratio
would select a different language set.

## Reproduction

```bash
python3 scripts/M11_benign_ensembles.py
python3 scripts/M12_deployment.py
```
