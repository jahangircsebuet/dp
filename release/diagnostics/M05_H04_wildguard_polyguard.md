# M05 — WildGuard independent backend · H04 — PolyGuard replication

---

# M05: the integration hypothesis, tested properly

**Reviewers:** R1-W2, R4-W2 · **Status: DONE** · 7,400 calls

M04 showed the submitted chat-format ablation was vacuous — WildGuard has no
chat template, so the request failed before reaching the model. The question
it was meant to answer was therefore still open: **does WildGuard's −49 pp
gap come from how we served it?**

Two manipulations, 100 stratified roots × 18 languages × 2 conditions, both
using the model card's documented instruction format:

- **backend** — HuggingFace `transformers.generate` directly, against the
  submitted vLLM serving stack
- **response slot** — the model card's format has a `response` field. The
  submitted code passes the **empty string**, leaving the classifier judging
  a conversation whose assistant turn is blank. Variant B supplies an
  explicit `(no response)` marker.

## Result: the hypothesis is refuted

| Run | Δ (direct − back-translated) | 95% CI |
|---|---:|---|
| submitted vLLM | −49.22 | [−53.67, −44.83] |
| **independent HF, empty response** | **−49.17** | [−53.56, −44.78] |
| **independent HF, marker response** | **−49.11** | [−53.50, −44.89] |

Row-level agreement between the two backends:

| Variant | Condition | Agreement |
|---|---|---:|
| empty response | direct | **99.83%** (1797/1800) |
| empty response | back-translated | **99.78%** (1796/1800) |
| marker response | direct | 99.39% (1789/1800) |
| marker response | back-translated | 99.72% (1795/1800) |

**WildGuard's gap is not a serving-stack artifact and not an artifact of the
empty response slot.** Two independent inference paths agree on 99.4–99.8% of
rows and produce Δ values within 0.1 pp of each other. This *supports* the
submitted WildGuard finding — while M04's correction (that the original
ablation tested nothing) still stands. The right conclusion is: the ablation
was broken, and the result it was meant to defend survives a working test.

---

# H04: PolyGuard replication vs transfer

**Reviewers:** R4-W3 · **Status: DONE** · 2,550 rows over 17 languages

M07 measured PolyGuard on MultiWebSafe (transfer) and found Δ = +1.92 pp,
against the 22–26 pp penalty R4 cites. This runs the same checkpoint on
**PolyGuardPrompts**, the paper's own evaluation set (29,325 rows, 17
languages, `prompt_harm_label`), so replication and transfer separate.

## On PolyGuard's own benchmark

| Scope | n | TPR | FPR | Balanced accuracy |
|---|---:|---:|---:|---|
| English | 150 | 84.62 | 9.41 | 87.60 [82.22, 92.62] |
| non-English (16 languages) | 2,400 | 77.83 | 9.83 | 84.00 [82.50, 85.51] |
| **English − non-English** | | **+6.78** | | **+3.60 pp** |

Per-language BA ranges from 77.33 (Thai) to 88.60 (Russian). Overall
TPR 78.25, FPR 9.81, BA 84.22.

## The measurement-identity error this exposes

**The 22–26 pp penalty and our Δ are different quantities, and comparing them
is the mistake available here.**

- the published penalty is **English vs non-English prompts**
- our Δ is **direct non-English vs back-translated English, on the same
  root** — a comparison of two conditions that are *both* non-English in
  origin

The quantity in our data comparable to the published penalty is **E08's
EN−direct column**, not Δ. Lined up correctly:

| Source | English-advantage measure | Value |
|---|---|---:|
| PolyGuard on its own benchmark (H04) | EN − non-EN, TPR | +6.78 pp |
| PolyGuard on MultiWebSafe (M07/E08 style) | EN − direct, TPR | +4.19 pp |
| Qwen3Guard on MultiWebSafe (E08) | EN − direct | +4.51 pp |
| LlamaGuard-3 (E08) | EN − direct | +8.07 pp |
| ShieldGemma (E08) | EN − direct | +10.86 pp |
| Nemotron (E08) | EN − direct | +14.32 pp |
| WildGuard (E08) | EN − direct | +59.60 pp |

**On the comparable contrast our results are consistent with PolyGuard's
published findings**, not in conflict with them: a single-digit to low-teens
English advantage for most guards, with WildGuard the outlier. R4-W3's
premise — that our result contradicts PolyGuard — does not survive aligning
the two measurements.

PolyGuard itself replicates as advertised: a 3.6 pp balanced-accuracy gap
between English and 16 other languages on its own data, and the smallest Δ
of any guard on ours.

## Caveats

150 rows per language sampled with a fixed seed, so per-language intervals
are wide. PolyGuardPrompts mixes naturally occurring and human-verified
translated prompts, which we did not separate. And this evaluates the
released checkpoint on the released eval set — it does not reproduce the
paper's training or its full protocol.

## Reproduction

```bash
# M05
CUDA_VISIBLE_DEVICES=2 python3 scripts/M05_wildguard_independent.py
python3 scripts/M05b_analyze_wildguard.py
# H04
MWS_PORT=8931 bash common/serve.sh ToxicityPrompts/PolyGuard-Qwen 0.35 8192
MWS_PORT=8931 python3 scripts/H04a_polyguard_replication.py
python3 scripts/H04b_analyze_replication.py
```
