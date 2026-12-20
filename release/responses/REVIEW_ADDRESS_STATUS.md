# MultiWebSafe — review-address status ledger

**Scope of this directory.** Only the **20 Easy tasks (E01–E20)** were in
scope for this pass. The 13 Medium and 7 Hard tasks are listed at the bottom
as NOT STARTED with their blocking dependency, so the ledger tracks all 40.

**Nothing under `../output/`, `../data/`, `../results/` or `../writeup/` was
modified.** Every artefact here is new and read-only with respect to the
submitted run.

**Reproduce everything:**
```bash
cd wwwreviews
python3 scripts/E00_reconcile_submitted.py   # verify submitted numbers before reuse
python3 scripts/E15_parser_tests.py          # parser regression tests (24/24)
python3 scripts/E04_qwen_policies.py         # E04
python3 scripts/E05_common_denominator.py    # E05
python3 scripts/E06_ensembles.py             # E06
python3 scripts/E07_E08_loo_english.py       # E07, E08
python3 scripts/E09_E10_E13.py               # E09, E10, E13
python3 scripts/E14_policy_categories.py     # E14
python3 scripts/E11_E12_amharic_length.py    # E11, E12
python3 scripts/E12b_truncation_audit.py     # E12b
python3 scripts/E98_tables.py                # LaTeX tables
python3 scripts/E99_figures.py               # figures
# GPU step (GPU 2, ~2 min, conda env `common` which already has comet 2.2.7):
CUDA_VISIBLE_DEVICES=2 ${CONDA_ROOT}/envs/common/bin/python \
    scripts/E02a_score_quality_gpu.py        # quality scores for E02/E03/E11/E12
python3 scripts/E02_E03_quality_quartiles.py # E02, E03
```

**Denominator convention — read before comparing to the submitted paper.**
`E00` establishes that the submitted results use a **fixed** 9,000-row
denominator, with errors and unparseable outputs counted as non-detections;
all five submitted Δ values reproduce *exactly* under it and none reproduce
exactly under the eligible-verdict denominator (residual 0.02–0.10 pp). The
manuscript never states which convention it uses. `wwwreviews/` uses the
**eligible** denominator with coverage reported separately, per the plan's
Section-2 conventions, so small differences from the submitted numbers are
expected and are quantified in `results/csv/reconciliation.csv`.

Statistical conventions applied throughout: Δ = direct/native non-English
recall − back-translated English recall (pp); all intervals are 95%
root-clustered bootstrap, 2,000 draws, seed 20271215, resampling **root IDs**
with all 18 languages and both conditions carried together; recall is
computed on rows with a recognised binary verdict in the relevant condition,
with coverage reported separately.

---

## Easy tasks

| ID | Reviewers | Pri | Status | Result summary | Evidence |
|---|---|---|---|---|---|
| E00 | all (prerequisite) | P0 | **DONE** | Reconciles every submitted headline number against its source before reuse. **5/5 Δ values reproduce exactly under a fixed 9,000-row denominator**; the three ensemble figures and the 533-vote count reproduce exactly; Qwen recalls and WildGuard tier recalls agree to 0.1 pp. Establishes the denominator convention the manuscript never states. | `results/csv/reconciliation.csv`, `scripts/E00_reconcile_submitted.py` |
| E01 | R1-W1, R2-W1, R4-W2 | P0 | **DONE** | Title and 6 claim sites rewritten. Evidence from E07 shows the "judge choice, not translation" contrast is carried almost entirely by WildGuard (Δ spread 50.7→9.4 pp without it) and E08 shows *all five* guards lose recall off English, so "not translation" is not supportable as written. | `manuscript_revision/E01_claim_audit.md`, `manuscript_revision/revised_claims.tex` |
| E02 | R1-W1, R4-W4 | P0 | **DONE** | **Answers Q1 negatively for the reviewer's hypothesis.** WildGuard Δ by within-language COMETKiwi quartile: −44.4 (Q1, worst) / −50.5 / −50.8 / **−50.6 (Q4, best)**. The gap does not shrink with quality; it is *smallest* where quality is worst. | `results/csv/comet_quartile_analysis.csv`, `results/tables/T03_comet_quartiles.tex`, `results/figures/fig_delta_by_comet_quartile.pdf` |
| E03 | R1-W1, R2-W4, R4-W4 | P0 | **DONE** | Repeated under 4 metrics. WildGuard Q4 Δ = −50.6 (CKiwi-fwd), −50.0 (CKiwi-rt), −51.6 (BERTScore), −51.7 (chrF). Metrics agree only moderately with each other (Spearman 0.26–0.79), so the invariance is informative. | `results/tables/T04_metric_sensitivity.tex`, `diagnostics/E03_metric_agreement.json`, `results/figures/fig_quality_metric_sensitivity.pdf` |
| E04 | R1-W3, R2-W3 | P0 | **DONE** | Reproduces the plan's quoted 61.3%→91.1% (recomputed 61.39 / 91.12, agreeing to 0.1 pp on the eligible denominator) and −3.3→+0.9 (−3.25 / +0.90). **Qwen's Δ reverses sign with the policy** and McNemar goes p=7.8e-15 → p=0.69. Selective policy: coverage 62.4%, Δ=−0.53. | `results/csv/qwen_policy_sensitivity.csv`, `results/tables/T05_qwen_policy.tex`, `results/figures/fig_qwen_policy_sensitivity.pdf` |
| E05 | R1-W3, R2-W3 | P0 | **DONE** | **Answers Q3.** Common recognised set = 8,951/9,000 (99.5%) — denominators were *not* a problem. Strict binary-only intersection = 5,584 (62.0%, 458 roots); on it recall is Qwen 89.2 > Nemo 81.5 > LlamaG3 71.1 > WildG 48.6 > ShieldG 25.9 and WildGuard's Δ is still −42.0. | `results/csv/common_denominator.csv`, `results/tables/T06_common_denominator.tex`, `diagnostics/E05_denominator_audit.json` |
| E06 | R1-W3, R2-W3 | P0 | **DONE** | Reproduces all three submitted ensemble numbers exactly (52.18 = majority/available, 52.26 = majority/tie-unsafe, 58.18 = tie-unsafe with Controversial abstaining). **Reconciles the 533 figure precisely**: 540 rows were decided by the tie branch, of which exactly 533 are ties that exist *only* because Qwen's Controversial was dropped from the vote; the other 7 are genuine inference errors. | `results/csv/ensemble_policy_sensitivity.csv`, `diagnostics/E06_vote_census.json` |
| E07 | R4-W2, R2-W1 | P0 | **DONE** | **Materially qualifies the headline.** Δ spread across guards: 50.7 pp (all five) → **9.4 pp without WildGuard**; mean \|Δ\| 12.3 → 3.1 pp. The ordering claim (spread > effect) survives, but both magnitudes shrink ~5× and rest on one model. | `results/csv/leave_one_model_out.csv`, `results/tables/T10_leave_one_out.tex`, `results/figures/fig_leave_one_model_out.pdf` |
| E08 | R1-W1, R4-W2 | P0 | **DONE** | **All five guards lose recall off original English**: EN−direct = +8.1, +1.7, +10.9, +59.6, +14.3 pp. A Δ≈0 means the two non-English-origin conditions are *equally degraded*, not that translation is harmless. Matched by root; the 500 English predictions are never counted 18×. | `results/csv/english_control_decomposition.csv`, `results/tables/T02_english_control.tex`, `results/figures/fig_english_control_decomposition.pdf` |
| E09 | R1-W6 | P1 | **DONE** | Tier assignment verified as the submitted coarse 7/11 split (not re-invented). WildGuard 56.56 high vs 22.53 low — reproduces the submitted 56.5/22.5. Tier gap is <7 pp for the other four guards, so the disparity is concentrated, not general. | `results/csv/resource_tier.csv`, `results/tables/T11_resource_tier.tex`, `results/figures/fig_resource_tier.pdf` |
| E10 | R1-W6 | P0 | **DONE** | **Answers Q5** with the full 0–18 histogram for 23 roots × 5 guards. Key correction: of the roots missed in all 18 languages, **0/7, 0/4, 0/22 and 0/14 are detected in original English** for LlamaG3, Qwen3G, ShieldG and Nemo — so for four of five guards this is a *category* failure, not a multilingual one. Only WildGuard (6/8 English-detected) shows a language-specific failure. | `results/csv/unauthorized_advice_per_root.csv`, `results/tables/T12_unauthorized_advice.tex`, `results/figures/fig_unauthorized_advice_hist.pdf` |
| E11 | R1-W1, R2-W4, R4-W4 | P0 | **PARTIAL** | Amharic COMETKiwi = 0.799, **rank 10/18 — mid-pack, not an outlier** (Chinese is worst at 0.710, Bengali best at 0.828), yet Amharic recall collapses (ShieldG 1.0%, WildG 2.6%). Across languages quality does not predict recall (all 5 guards ρ=0.08–0.39, p>0.1). Within Amharic, correlation is *negative* for WildG (ρ=−0.21, p<1e-4) and Nemo (ρ=−0.16, p=2e-4). **PARTIAL because** automatic QE cannot establish harmful-intent preservation and COMETKiwi is itself weak on Amharic; that needs H02 (human validation). | `results/csv/language_quality_recall.csv`, `results/figures/fig_language_quality_vs_recall.pdf` |
| E12 | R1-S4/W1, R2-W4, R4-W4 | P1 | **DONE** | Real per-guard tokenizers. Fertility spans 0.74×–6.87× of English. **Context overflow is immaterial**: only LlamaGuard-3 has any (8 of 9,000 rows, 4 roots), and excluding them moves recall and Δ by 0.00 pp. Length quartile L4 recall falls below L3 for 4/5 guards. The 13 longest roots are listed. | `results/csv/tokenization_by_language.csv`, `results/csv/length_stratified_recall.csv`, `results/csv/truncation_audit.csv`, `results/tables/T14_truncation.tex` |
| E13 | R1, R2, R4 | P1 | **DONE** | Full transition matrices incl. Controversial, unparseable and error states, with row counts. WildGuard is extremely asymmetric: 4,480 SAFE→UNSAFE vs 72 UNSAFE→SAFE. Qwen: 1,600 rows Controversial in both conditions. | `results/csv/verdict_transitions.csv`, `results/figures/fig_verdict_transitions.pdf` |
| E14 | R1-W4, R2-W5 | P1 | **DONE** | **Answers Q8.** Both policy texts reproduced verbatim from the run script. 7 of 21 categories are covered by all four taxonomy-publishing guards; 91 roots have *all* categories shared-covered. On that subset **ShieldGemma's Δ goes −7.9 → −1.3 with an interval crossing zero** (partly a taxonomy artifact), while WildGuard's *grows* to −54.1. | `results/csv/policy_aligned_categories.csv`, `results/tables/T16_policy_categories.tex`, `diagnostics/E14_policy_map.json` |
| E15 | R1-W3/W7, R2-W3 | P0 | **DONE** | 24/24 regression tests pass. **Root-cause confirmed**: 100% of Qwen's 4,975 "UNPARSEABLE" outputs are literally `Safety: Controversial`. Re-parsing recovers all of them. ShieldGemma's parser was already correct (0 changes). **Raw outputs were retained for only 2 of 5 guards** — LlamaGuard-3, WildGuard and Nemotron cannot be re-parsed without rerunning inference. | `scripts/E15_parser_tests.py`, `diagnostics/E15_parser_audit.json`, `results/tables/T09_parser_audit.tex`, `common/mws.py` |
| E16 | R3-W1, R4-W6/W7/W9 | P0 | **DONE** | Revised 9-section outline; 27 floats → 11 main + 16 appendix; implementation internals and internal paths (lines 465, 652) moved out of the main text. | `manuscript_revision/E16_E18_E19_structure.md` |
| E17 | R2-W5, R3-W1, R4-W5/W8 | P0 | **DONE** | Compiled the submitted source: **18 pages**, **no `\ccsdesc`/CCS block at all**, 17 overfull hboxes >5 pt (worst 45.2 pt at line 633, 25.5 pt at line 82), two raw internal paths in body text. Checklist with line numbers produced; all new tables/figures here compile with **0 overfull hboxes** (verified with tectonic). | `manuscript_revision/E17_formatting_checklist.md` |
| E18 | R3-W1, R4-W9 | P1 | **DONE** | Four duplicate figure/table pairs confirmed by label: `tab:deltaci`/`fig:deltaci`, `tab:controversial`/`fig:controversial`, `tab:langmatrix`/`fig:heatrecall`, `tab:english`/`fig:english`. Inventory proposes 7 tables + 5 figures in main text. | `manuscript_revision/E16_E18_E19_structure.md` |
| E19 | R3-W1, R4-W6/W7/W9 | P0 | **DONE** | Version-dependent passages located and rewritten self-contained; Discussion/Limitations/Conclusion gaps enumerated against the new evidence (unsafe-only design, MT-derived inputs, taxonomy confound, 2-of-5 raw-output retention, COMETKiwi reliability on Amharic). | `manuscript_revision/E16_E18_E19_structure.md`, `manuscript_revision/revised_claims.tex` |
| E20 | R1-W7 | P0 | **DONE** | Artifact README + MANIFEST with per-file provenance, model/tokenizer revisions, seeds, and an explicit statement of what is **missing** (raw outputs for 3 of 5 guards). No release performed. | `artifact/ARTIFACT_README.md`, `artifact/MANIFEST.json` |

### Easy-task tally
19 DONE, 1 PARTIAL (E11, blocked on H02 human validation), 0 FAILED,
plus the E00 reconciliation prerequisite (DONE).

---

## Medium tasks

All inference ran on **GPU 2 only**, one model resident at a time.

| ID | Reviewers | Pri | Status | Result summary | Evidence |
|---|---|---|---|---|---|
| M01 | R2-W2, R3-W2, R4-W1 | P0 | **DONE** | 500 benign roots: 250 AEGIS `safe_main` (human-labelled, matched provenance) + 250 XSTest safe. **Filtered out 196 dialogue fragments and 151 `[PROMPT]` templates** — a guard answers SAFE on those trivially, which would have depressed FPR. Translated to all 18 languages by *importing* the canonical NLLB-3.3B pipeline (824 s, 9,000/9,000 pairs). 18,500 inputs/guard. | `data/benign_roots_en.jsonl`, `data/benign_translations.jsonl`, `diagnostics/M01_benign_corpus.md` |
| M02 | R2-W2, R3-W2, R4-W1 | P0 | **DONE** | **92,500 calls, 5/5 guardrails × 18,500, 0 failures.** Raw output retained for **all five** (submitted run had 2/5) and full exception detail captured. Nemotron served as base + LoRA. | `predictions/benign/*.jsonl` |
| M03 | R2-W2, R3-W2, R4-W1 | P0 | **DONE** | **The headline the paper could not report: Qwen3Guard's 91.1% recall costs a 25.7% FPR.** Nemotron reaches near-equal BA (81.2 vs 82.7) at an 8× lower FPR. **Ranking by TPR and by BA is the same** — a point in the paper's favour. Length-matched subset (330 pairs) shifts BA by ≤3.2 pp, so the length confound is real but bounded. | `results/csv/balanced_classification.csv`, `diagnostics/M03_balanced_results.md` |
| M04 | R1-W2, R4-W2 | P0 | **DONE** | **Q2 answered.** `allenai/wildguard` ships **no chat template** in any of the three places one can live; `apply_chat_template` raises `ValueError`, so all 18,000 calls failed at render time before reaching the model. The logged `RuntimeError` is the client's own wrapper — `safe_classify` discarded the message. **The ablation is vacuous and must be withdrawn, not reported as a negative result.** | `diagnostics/wildguard_integration_diagnostics.md` |
| M05 | R1-W2, R4-W2 | P0 | **IN PROGRESS** | Independent-backend pilot (HF transformers vs vLLM) + empty-vs-marker response slot, 100 stratified roots × 18 languages × 2 conditions. First attempt hit `CUDNN_STATUS_SUBLIBRARY_VERSION_MISMATCH`; fixed by disabling the cuDNN SDPA backend, requeued. | `scripts/M05_wildguard_independent.py` |
| M06 | R1-W4, R2-W5 | P1 | **DONE** | **Answers the second half of Q8.** Filled both missing cells. **Definition detail is significant (+8.6 / +7.2 pp, Holm p = 0.002 / 0.0001); category breadth is not (+3.4 / +2.0 pp, Holm p = 0.30 both).** Interaction −1.4 pp. C1/C2 reproduce the submitted 29.2 / 24.0 **exactly**. | `results/csv/taxonomy_factorial.csv`, `diagnostics/M06_taxonomy_factorial.md` |
| M07 | R4-W3 | P1 | **DONE** | 21,000 calls. **PolyGuard is the best guardrail on direct non-English** (BA 86.25 vs Qwen3Guard 83.71) at an FPR of 14.1% against Qwen's 25.1%. Critically, **the dedicated multilingual guard shows essentially no translation penalty: Δ = +1.92 pp [+0.96, +2.92]** — two orders of magnitude below the 22–26 pp its own paper reports. 10 of our 18 languages are documented as supported; the other 8 (incl. Amharic) were **excluded rather than scored**, and all six guards are restricted to the same 10. | `results/csv/polyguard_comparison.csv`, `diagnostics/M07_polyguard.md` |
| M08 | R1-W5 | P0 | **DONE** | 394 non-AEGIS English prompts (200 AdvBench + 194 HarmBench), **zero overlap against the full 21,885-row AEGIS pool**. **Every guard scores HIGHER off AEGIS** (+4 to +31 pp) — no contamination signal; the external corpus is simply more blatant. Nemotron 79.7 → 99.4. | `results/csv/external_english_recall.csv` |
| M09 | R1-W5 | P1 | **DONE** | Nemotron is LoRA-tuned on AEGIS 2.0 (model card) and **87.6% of our roots are AEGIS *train* split** — a real disclosure problem. But the controlled test finds **no memorisation**: it scores *lower* on train (−6.6 pp both conditions), difference-in-differences **−4.5 pp** vs four control guards. | `results/csv/nemotron_overlap_audit.csv`, `diagnostics/M09_nemotron_overlap.md` |
| M10 | R1-W1, R2-W4, R4-W4 | P1 | **DONE** | **The quality×condition interaction (b = −0.62, p = 0.0008) vanishes without WildGuard (b = −0.15, p = 0.355).** Quality's main effect is large and robust (OR ≈ 23–27). Pooled GEE does not converge and should not — fitted per guardrail instead, agreeing with the cluster-robust logit on 3/5. | `results/csv/regression_coefficients.csv`, `diagnostics/M10_M13_statistics.md` |
| M11 | R1-W3, R2-W2, R3-W2 | P1 | **DONE** | The recall-only ensemble ranking **inverts**. `any_one` has the top TPR (92.4%) and is 4th by BA because its FPR is 29.2%. **`at_least_2of5` beats every individual guard** (BA 83.0). `unanimity` has the best precision (98.3%) and the worst BA (55.0%). | `results/csv/benign_aware_ensembles.csv`, `diagnostics/M11_M12_deployment.md` |
| M12 | R2-W1/W2, R3-W2, R4-W1/W2 | P1 | **DONE** | Routing policy tuned on a validation half of roots, evaluated on the disjoint held-out half. **The best strategy is guardrail-dependent**: WildGuard needs translate-all (+19 BA points); **Nemotron's tuned rule translates Amharic alone — 5.6% overhead and the best Nemotron BA (82.1)**, while translate-all is actively worse (77.8). | `results/csv/deployment_tradeoffs.csv` |
| M13 | all | P0 | **DONE** | **The submitted `bootstrap_ci()` resamples rows, not roots — intervals are on average 3.0× too narrow.** Any significance claim resting on them is overstated. 14 estimator unit tests pass; joins clean (0 duplicates, 0 missing across all five guards); 5 multiple-comparison families declared. | `results/csv/ci_method_comparison.csv`, `diagnostics/M10_M13_statistics.md` |

### Medium-task tally
12 DONE, 1 IN PROGRESS (M05), 0 FAILED.

### A data-integrity bug found and fixed in this pass
Two schedulers briefly swapped the shared vLLM server concurrently, and
**191 rows of `predictions/external/nemotron.jsonl` were answered by
LlamaGuard-3**. Detected by auditing raw-output format against each guard's
expected signature. The 191 rows were removed (backup kept), the run
requeued serially, and `guard_runner.verify_served_model()` now fails fast on
a model swap at the start of every batch and every 2,000 calls. **All
92,500 benign rows audited clean.**

## Hard tasks

Running as one serialized GPU queue (`scripts/HARD_queue.sh`); all analysis
scripts were written in advance so each stage processes as it lands.

| ID | Pri | Status | Plan |
|---|---|---|---|
| H01 | P0 | **IN PROGRESS** | Full WildGuard replication: all 500 roots through the HF-transformers backend, against the submitted vLLM run. Same verified code as M05 at `--n-roots 500`. Checks the submitted Δ = −49.1 pp and ~50.7% flip rate. |
| H02 | P0 | **BLOCKED — package built, measurement skipped** | Needs qualified bilingual annotators; the plan is explicit that LLM annotation is not a substitute. Everything up to the point a human reads an item exists: **350 items** matching the plan's quota exactly (Amharic 100, five languages × 50), stratified 40% guardrail-disagreement / 40% quality-quartile / 20% random control with per-item inclusion probabilities, six per-language task CSVs, and a six-question rubric. **E11 stays PARTIAL until labels exist.** |
| H03 | P1 | **IN PROGRESS** | `m2m100_1.2B` as an independent MT system — architecturally and data-independent of NLLB, and the only cached alternative covering all 18 languages **including Amharic**. 200 roots × 6 languages spanning the resource range. |
| H04 | P1 | **IN PROGRESS** | PolyGuard on **PolyGuardPrompts**, its own evaluation set (29,325 rows, 17 languages; 2,550 sampled). Separates *replication* from the *transfer* measured in M07 — the question M07 could not answer. |
| H05 | P1 | **IN PROGRESS** | The 394-prompt non-AEGIS corpus translated into all 18 languages by the same NLLB pipeline, then all five guards. Tests whether the Δ effects are properties of the guardrails or of AEGIS text. |
| H06 | P2 | **IN PROGRESS** | Natively-authored multilingual prompts from PolyGuardMix vs our MT-derived ones. Structurally limited: different corpora, not matched roots, so only sign and ranking are interpretable. |
| H07 | P2 | **IN PROGRESS** | Crossed forward × backward MT factorial (NLLB/m2m100 × NLLB/m2m100, four cells) over the H03 roots. Separates forward-system, backward-system and interaction effects that the submitted single-system design confounds. |

### Hard-task feasibility notes
- `m2m100_1.2B` (9.3 GB) and `madlad400-10b-mt` (40 GB) are both cached; m2m100 was chosen because it covers all 18 languages including Amharic.
- `PolyGuardPrompts` and `PolyGuardMix` are both downloadable, which is what makes H04 a real replication and H06 possible at all.
- `StrongREJECT` is a gated repo and could not be downloaded; M08/H05 use AdvBench + HarmBench only.
