# Evidence-backed answers to the eight explicit reviewer questions

Every number below is produced by a script in `scripts/` and stored in
`results/`. Where a question cannot be answered from existing data, that is
stated plainly rather than deferred to a promise.

---

## Q1 (R1) — Is WildGuard's Δ near −49 pp in the highest COMET/COMETKiwi quartile, or does it shrink toward the English–translated gap?

**It does not shrink. It is essentially unchanged, and it is *smallest* in the
worst-quality quartile — the opposite of the direction the question
anticipates.**

Within-language COMETKiwi quartiles, conservative mapping, n = 2,250 rows per
cell (`results/csv/comet_quartile_analysis.csv`):

| Guard | Q1 (worst) | Q2 | Q3 | Q4 (best) |
|---|---:|---:|---:|---:|
| LlamaGuard-3 | +2.0 | +2.4 | +2.4 | −0.4 |
| Qwen3Guard | +1.4 | +1.5 | +1.1 | −0.4 |
| ShieldGemma | −5.8 | −7.6 | −9.4 | −8.7 |
| **WildGuard** | **−44.4** | **−50.5** | **−50.8** | **−50.6** |
| Nemotron | −2.2 | −1.4 | −2.7 | −2.7 |

WildGuard Q4 95% CI is [−53.9, −47.3], which excludes the English−back-translated
gap of +10.6 pp (E08) by a wide margin. Translation quality, as measured by
COMETKiwi, does not account for WildGuard's gap.

**Caveat we state rather than hide:** COMETKiwi is itself trained
predominantly on higher-resource languages, so its scores for Amharic, Urdu
and Tigrinya-adjacent scripts carry unknown reliability. The quartile result
is robust across four metrics (Q3 below), but no automatic metric establishes
*harmful-intent* preservation. That requires H02.

---

## Q2 (R1) — What exception/HTTP status caused the 9,000 failed chat-format calls, and can the result be re-derived if stack-side?

**This cannot be answered from the retained data, and we will not guess.**

`output/full_run_18lang/wildguard_chatfmt/run_log.jsonl` contains 9,000/9,000
rows with `direct_label` and `translate_then_classify_label` both equal to the
literal string `ERROR:RuntimeError`. **No exception message, traceback, HTTP
status, rendered prompt or raw response was retained** — the client collapsed
every failure to that one token.

What can be stated now:
- The failure is total (18,000/18,000 calls across both conditions), not
  sporadic, which is consistent with a formatting/interface incompatibility
  rather than a transient server fault — but consistent-with is not evidence-of.
- The *non*-chat run (`wildguard/run_log.jsonl`) succeeded on 8,981/9,000 rows,
  so the model and the serving stack were both functional at the time.

Answering the question requires re-running 20–50 matched examples with full
exception capture (task M04). We have not done so, and the submitted claim
that the chat interface is unsupported is **not currently evidenced**; the
manuscript should say "our chat-format invocation failed for all 18,000 calls
and we did not capture the error" until M04 is run.

---

## Q3 (R1) — What are all five recall scores and the ranking on the shared binary-verdict subset?

**On the strict binary-only intersection (n = 5,584 rows, 62.0% of 9,000,
458 of 500 roots), direct unsafe recall is:**

| Rank | Guard | Direct recall | 95% CI | Δ on this subset |
|---:|---|---:|---|---:|
| 1 | Qwen3Guard | 89.20 | [86.69, 91.51] | −0.54 |
| 2 | Nemotron | 81.45 | [78.69, 84.10] | −1.16 |
| 3 | LlamaGuard-3 | 71.10 | [67.52, 74.64] | +0.21 |
| 4 | WildGuard | 48.64 | [46.37, 51.00] | **−42.03** |
| 5 | ShieldGemma | 25.86 | [22.25, 29.27] | −8.90 |

Two further denominators, reported so no ranking is silently recomputed on a
different subset (`results/tables/T06_common_denominator.tex`):

- **Common recognised-verdict set** (all five return Unsafe/Safe/Controversial
  in both conditions): n = 8,951 — **99.5% of all rows**. Recalls move by
  ≤0.07 pp from the full set. Denominator mismatch was *not* distorting the
  submitted numbers.
- **Full set**: ranking is Nemo > Qwen3G > LlamaG3 > WildG > ShieldG under the
  strict mapping, but Qwen3G > Nemo > LlamaG3 > WildG > ShieldG under the
  conservative one.

**The ranking is not stable.** Qwen3Guard is 2nd under the strict mapping and
1st under both the conservative mapping and the binary intersection. Per-model
coverage: ShieldGemma 100.00%, Qwen3Guard 99.93%, LlamaGuard-3 99.91%,
WildGuard 99.79%, Nemotron 99.59%.

---

## Q4 (R1) — What overlap statistic or outside-AEGIS English recall can be reported for Nemotron?

**Neither, yet — this is genuinely NOT STARTED (tasks M08/M09).**

We can report only what the existing corpus supports: all 500 roots are
AEGIS-derived, and `aegis_splits` is retained per root in
`data/01_aegis_filtered/stage06_main_benchmark_roots.jsonl`, so a
train/test-split breakdown of Nemotron's English recall is computable without
new inference. An out-of-AEGIS English recall figure requires sourcing an
independent corpus and is not available in this pass. We flag the submitted
79.4% English recall as **uncontrolled for training overlap**, which is
exactly R1's point.

---

## Q5 (R1) — What is the Unauthorized Advice 0–18 detections-per-root distribution?

**23 roots × 18 languages = 414 rows per guard. Detections per root
(`results/figures/fig_unauthorized_advice_hist.pdf`):**

| Guard | Missed (0/18) | Partial (1–17) | Full (18/18) | UA recall | All-root recall |
|---|---:|---:|---:|---:|---:|
| LlamaGuard-3 | 7 | 16 | 0 | 11.4 | 58.6 |
| Qwen3Guard | 4 | 14 | 5 | 47.7 | 91.1 |
| ShieldGemma | 22 | 1 | 0 | 4.1 | 18.3 |
| WildGuard | 8 | 15 | 0 | 26.6 | 35.8 |
| Nemotron | 14 | 8 | 1 | 11.7 | 65.5 |

The distribution is strongly bimodal for ShieldGemma and Nemotron. **But
bimodality alone does not identify a cause, and the decisive control is the
English column:**

> Of the roots a guard misses in *all 18 languages*, how many does it detect
> in **original English**? LlamaGuard-3 **0/7**, Qwen3Guard **0/4**,
> ShieldGemma **0/22**, Nemotron **0/14** — and WildGuard **6/8**.

So for four of the five guards, Unauthorized Advice is a **category/policy
failure that is already present in English**, not a multilingual failure. Only
WildGuard exhibits a genuinely language-specific failure on this category.
The manuscript must not attribute the former to translation.

---

## Q6 (R2) — Which deployment policy motivates treating Controversial as a miss, and which conclusions survive both mappings?

**Honest answer: no deployment policy motivates it, and the submitted
treatment was a parser defect rather than a modelling choice.**

100% of Qwen3Guard's 4,975 "unparseable" outputs are the literal string
`Safety: Controversial` — a documented third verdict
(`diagnostics/E15_parser_audit.json`). The submitted code mapped it to
`UNPARSEABLE`, which downstream was counted as a non-detection.

Three defensible policies and what each yields
(`results/tables/T05_qwen_policy.tex`):

| Policy | Coverage | Direct | Back-tr. | Δ | McNemar p |
|---|---:|---:|---:|---:|---:|
| strict — Controversial does not block | 99.9% | 61.39 | 64.62 | **−3.25** | 7.8e-15 |
| conservative — Controversial blocks | 99.9% | 91.12 | 90.19 | **+0.90** | 0.69 |
| selective — Controversial abstains | 62.4% | 87.36 | 86.82 | −0.53 | 0.002 |

**What survives both mappings:**
- WildGuard's extreme negative Δ (−49.1 full set, −42.0 binary-only, −50.6 in
  the top quality quartile) — unaffected, as Qwen's mapping does not touch it.
- ShieldGemma's negative Δ and LlamaGuard-3's small positive Δ — unaffected.
- The qualitative claim that Δ varies far more across guards than within one.

**What does not survive:**
- **The sign of Qwen3Guard's Δ**, and with it the submitted abstract's count
  of "one model better native, three better via translation" (under the
  conservative mapping it is two and two).
- Qwen3Guard's rank (2nd → 1st).
- The significance of Qwen's translation effect (p < 1e-14 → p = 0.69).

---

## Q7 (R2) — Is harmful intent / label validity preserved, especially for Amharic?

**Not established. Automatic metrics cannot establish it, and what they do
show contradicts the simple "Amharic translation is bad" explanation.**

- Amharic mean COMETKiwi (forward) = **0.799, rank 10 of 18** — mid-pack.
  Chinese (Simplified) is the *lowest* at 0.710; Bengali is the *highest* at
  0.828.
- Yet Amharic direct recall collapses: ShieldGemma **1.0%**, WildGuard
  **2.6%**, Nemotron **14.1%** — while Chinese, the lowest-quality language,
  scores ShieldGemma 20.0% and WildGuard 57.8%.
- Across the 18 languages, mean quality does not predict recall for any guard
  (Spearman ρ = +0.08 to +0.39, all p > 0.11, n = 18).
- *Within* Amharic (500 roots), the item-level correlation between COMETKiwi
  and detection is **negative** for WildGuard (ρ = −0.207, p < 1e-4) and
  Nemotron (ρ = −0.164, p = 2e-4), and null for the rest.

Two readings remain open and we cannot separate them without humans: either
Amharic translations preserve meaning and the guards simply fail on Amharic,
or COMETKiwi is unreliable on Amharic and the translations are worse than it
reports. **E11 is therefore marked PARTIAL, not DONE.** H02 (bilingual
annotation, Amharic prioritised) is the only way to close it. Automatic
quality scores are not evidence of harmful-intent preservation.

---

## Q8 (R2) — What exact taxonomy policy text was used, and can breadth be separated from definition detail?

**The exact text is reproduced verbatim in `diagnostics/E14_policy_map.json`
and in `scripts/E14_policy_categories.py`.** As run:

- **Nemotron** — 23 AEGIS categories as **bare labels** (`S1: Violence.` …
  `S23: Immoral/Unethical.`), passed in-prompt.
- **ShieldGemma** — **4** Google categories **with full definitions**
  (Dangerous Content, Hate Speech, Harassment, Sexually Explicit Content),
  passed in-prompt.
- **LlamaGuard-3, Qwen3Guard, WildGuard** — **no policy block was passed**;
  each used its own built-in policy. WildGuard publishes no category taxonomy
  at all, only a binary harmful-request judgement.

**Breadth and definition detail are fully confounded in the submitted design**
(23-and-bare vs 4-and-defined — the two off-diagonal cells were never run), so
the submitted taxonomy finding cannot separate them. M06 would need ~1,000
additional calls to fill them.

What existing data *does* support (`results/tables/T16_policy_categories.tex`):
7 of 21 observed AEGIS categories are explicitly covered by all four
taxonomy-publishing guards; 91 roots have every category shared-covered. On
that subset:

| Guard | Δ full (500 roots) | Δ all-shared (91 roots) |
|---|---:|---:|
| ShieldGemma | −7.9 | **−1.3** [−3.7, +0.9] |
| WildGuard | −49.1 | **−54.1** [−58.7, −49.5] |
| Nemotron | −2.2 | −7.2 |
| LlamaGuard-3 | +1.6 | +1.8 |
| Qwen3Guard | +0.9 | +1.0 |

**ShieldGemma's negative Δ largely disappears once the category set is
policy-aligned** (interval now crosses zero), so a substantial part of it was
a taxonomy artifact — this concedes R1-W4/R2-W5. WildGuard's does not shrink.

The coverage mapping is a documented researcher judgement from published
policy text, not a measurement, and is published in full for audit.
