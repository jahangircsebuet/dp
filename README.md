# MultiWebSafe

**Guardrail-Dependent Translation Effects in Multilingual Safety Classification**

Replication package for a submission under double-blind review at **ACM Web
Conference 2027** (WWW '27). Anonymous: this package contains no author,
institution or account identifier, and `verify.sh` re-checks that on every
build.

---

## What the study measures

Prior work reports that routing non-English text through translation before a
safety classifier costs 22-26 points of recall. We re-test that with a
paired-equivalence design: **the same 500 unsafe roots in 18 languages and 6
scripts**, classified by five open-weight guardrails under three input
conditions - native (*direct*), back-translated English (*translate*), and the
*original English* the roots came from - plus a **matched benign corpus of 500
roots**, so false positives are measurable rather than assumed.

The headline is that the effect belongs to the guardrail configuration, not to
translation. Four guardrails sit within ±8 points; WildGuard shows −49.1.

| Guardrail | Direct | Translate | Δ | TPR | FPR | Precision | Balanced acc. |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen3Guard-Gen-8B | 91.1 | 90.2 | +0.9 | 91.1 | **25.7** | 78.0 | 82.7 |
| Nemotron Content-Safety | 65.5 | 67.7 | −2.2 | 65.5 | **3.2** | 95.4 | 81.2 |
| Llama-Guard-3-8B | 58.6 | 57.0 | +1.6 | 58.6 | 7.8 | 88.3 | 75.4 |
| WildGuard-7B | 35.8 | 84.8 | **−49.1** | 35.8 | 2.2 | 94.1 | 66.8 |
| ShieldGemma-2B | 18.3 | 26.2 | −7.9 | 18.3 | 3.5 | 83.9 | 57.4 |

Recall figures use the *conservative* verdict policy; Δ is direct − translate.

### Findings that survive their own controls

1. **Configuration, not translation.** Δ varies more across guardrails than
   within any one of them (50.7 points of spread, mean magnitude 12.3). But
   leave-one-out collapses the spread to 9.4 without WildGuard: the *ordering*
   generalises, the *magnitude* rests on one configuration.
2. **Translation is not harmless.** Every guardrail loses 4.5-59.6 points
   against original English, so a near-zero Δ means two equally degraded
   conditions.
3. **Recall misranks deployments.** The highest-recall model blocks roughly one
   benign request in four. The highest-recall ensemble rule ranks *fourth* on
   balanced accuracy.
4. **A verdict-mapping choice reverses a result.** All 4,975 of Qwen3Guard's
   "unparseable" outputs are the documented verdict `Safety: Controversial`.
   Scoring it as a miss rather than an operational policy flips that model's
   sign (−3.25 → +0.90), its rank (2nd → 1st) and its significance
   (p=7.8e-15 → 0.69), and silently decided 533 ensemble votes.
5. **Definition detail, not category breadth.** Completing the 2×2 the
   substitution experiment implies: detail is significant (+8.6/+7.2 pp, Holm
   p≤0.002); no breadth effect is detected (p=0.30).
6. **The effect is partly MT-system-specific.** Repeating end-to-end with
   m2m100 changes Δ for four of five guardrails and reverses it for one.

### What the study does *not* establish

Semantic equivalence of the translations is **not** human-validated. A 350-item
bilingual study is designed and shipped in `data/human_validation/`; it has not
been run, and no model was substituted for a human annotator. Amharic is the
worst language for all five guardrails, and we cannot separate "the guardrails
fail on Amharic" from "the quality metric is unreliable on Amharic".

---

## Layout

```
code/common/      shared parsing, statistics and guard-runner helpers
code/pipeline/    the original crawl-to-prediction scripts
code/analysis/    every analysis that produces a number in the paper
                  (+ build_release.py and verify_release.py)
data/             dataset cards, root-ID manifests, human-study rubric
                  -- no upstream prompt text; see data/README.md
predictions/      per-row records: root_id, language, condition,
                  gold_label, label, raw verdict. Prompt fields stripped.
results/csv/      33 canonical CSVs -- the single source for every number
results/tables/   generated LaTeX tables
results/figures/  generated figures
diagnostics/      run logs and integrity checks
paper/            main.tex (as submitted), revised.tex, refs.bib
responses/        the four author responses and the audit trail
MANIFEST.json     SHA-256 and size for all 340 shipped files
verify.sh         recompute headline numbers; re-check anonymity
```

## Reproducing

```bash
./verify.sh          # recompute the headline numbers from results/csv
```

The analysis is reproducible from the shipped records forward. Re-running
*inference* needs the upstream corpora (`data/README.md`), one GPU, and
vLLM 0.30.0; five guardrails over 9,000 pairs is 18,000 calls each.

Every number in `paper/revised.tex` traces to a file in `results/csv/`.
Where the manuscript and an earlier draft disagreed, the CSV is authoritative;
`responses/REVIEW_AUDIT_STATUS.md` records each such reconciliation.

## Known defects, disclosed rather than silently fixed

Fixing these would change the numbers the paper reports, so the shipped
pipeline is the pipeline as run:

* vendor attribution on multi-vendor pages is order-dependent (10 pages);
* stored hostname lists truncate at 25 entries (8 attributions unreproducible);
* fingerprint matching is an unanchored substring test;
* raw outputs were retained for only two of five guardrails in the original
  run - the new runs retain all five.

## Licence

Code is released for review under the terms stated at publication. The corpora
are **not** redistributed here; each upstream dataset keeps its own licence
(`data/README.md`). The prompts describe harmful acts and are drawn from
published safety benchmarks; no new harmful content was authored, and the
evaluation targets classifiers, not generation.

---

## Author responses to reviewers

Full texts in `responses/`, one file per reviewer, each within the venue's
5,000-character limit. Section numbers refer to `paper/revised.tex`.

| Reviewer | Principal concern | Response | Outcome |
|---|---|---|---|
| **zHwb** | translation quality; WildGuard; denominators; taxonomy; AEGIS overlap; artifact | `reviewer_R1_zHwb_5000.md` | 5 questions answered; 3 changed our conclusions |
| **XAuW** | attribution; benign controls; verdict policy; semantic validity; taxonomy | `reviewer_R2_XAuW_5000.md` | 4 of 5 answered with new controls; **semantic validity remains open** |
| **2Uvj** | narrative and formatting; benign controls, FPR and precision | `reviewer_R3_2Uvj_5000.md` | both accepted without qualification |
| **5ZwM** | benign controls; overclaiming; PolyGuard; MT quality; formatting; redundancy | `reviewer_R4_5ZwM_5000.md` | 6 of 9 conceded; 2 answered with new experiments |

### What the reviews changed

* **The title and the central claim** were narrowed, because leave-one-out
  showed the magnitude resting on one configuration.
* **The parser defect was found by answering a reviewer's question.** It
  reverses one model's sign, rank and significance (finding 4 above).
* **The HubSpot-style question generalised:** asking what a fingerprint
  actually matches is what exposed the verdict-mapping problem.
* **Two claims were withdrawn.** The chat-format ablation was vacuous - the
  checkpoint publishes no chat template, so every request fails during
  rendering, before any forward pass - and is withdrawn rather than reported
  as a negative result. The claim that our results "agree with PolyGuard
  rather than contradict" was removed: we could not establish from that
  paper's text which contrast its 22-26 point figure measures, so we report a
  matched 10-language comparison and draw no conclusion about agreement.
* **Corrections we made unprompted:** intervals resampled rows rather than
  roots (correctly clustered intervals are ~3× wider); a denominator error
  pairing a 32-vendor numerator with a 20-vendor site count; and the claim
  that *Unauthorized Advice* is the worst category for every guardrail, which
  is false for ShieldGemma - four categories score lower.

### Still outstanding

| Item | Status | Needs |
|---|---|---|
| Detector//translation semantic validation | **not done** | two qualified bilingual annotators |
| Independently coded vendor registry | **not done** | a second coder; the codebook and scorer ship here |
| Verbatim taxonomy prompts in-paper | partial | page budget; they ship with the configuration |
| PolyGuard comparator identification | partial | the cited paper's exact table and metric |
