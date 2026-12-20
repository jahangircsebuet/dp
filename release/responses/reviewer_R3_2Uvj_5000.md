We thank the reviewer; both concerns are accepted without qualification. Sections refer to the revised manuscript.

**W2 - Benign evaluation and false positives.** We built the missing half rather than argue around it: a paired benign corpus of **500 English roots** (Sec. 4.5). 250 human-labelled safe items from the *same* AEGIS file, annotators and label process as our unsafe roots, so the contrast is not confounded by corpus; and 250 XSTest safe prompts, which resemble unsafe requests without being unsafe, making over-refusal measurable. Translated into the same 18 languages: **92,500 calls, 0 failures.**

One construction detail mattered. AEGIS rows are single turns from multi-turn dialogues, so many "safe" rows are continuations with no visible request and others are templates with placeholder slots. A guardrail answers SAFE on these trivially, which would depress FPR; we excluded 196 and 151 such rows and report the counts (Sec. 4.5).

Direct non-English, both classes (Sec. 6.1, Table 3):

| Guard | TPR | FPR | Prec. | Bal.acc. |
|---|---:|---:|---:|---:|
| Qwen3Guard | 91.1 | **25.7** | 78.0 | 82.7 |
| Nemotron | 65.5 | **3.2** | 95.4 | 81.2 |
| LlamaGuard-3 | 58.6 | 7.8 | 88.3 | 75.4 |
| WildGuard | 35.8 | 2.2 | 94.1 | 66.8 |
| ShieldGemma | 18.3 | 3.5 | 83.9 | 57.4 |

**Qwen3Guard's 91.1% recall costs a 25.7% false-positive rate** - roughly one benign request in four, and a precision of 78.0 against Nemotron's 95.4. Nemotron's balanced accuracy is 1.5 points lower at an eightfold lower FPR; we report that as a point-estimate difference, not as equivalence, since no paired test was run. The recall *ordering* survives, which supports the original analysis, but its interpretation does not: the first-to-second gap shrinks from 25.6 points of recall to 1.5 of balanced accuracy, and the leader over-blocks.

The ensemble conclusions change as you anticipated: any-one-votes-unsafe has the highest recall of any configuration (92.4%) and ranks **fourth** by balanced accuracy because its FPR is 29.2%, while a second vote beats every individual guardrail (83.0). Unsafe prompts are longer than benign (median 76 vs 49 chars), so we add a length-matched check: on 330 matched root pairs every guardrail loses <=3.2 points and no ordering changes (Sec. 6.1). All deployment statements are restricted to the evaluated sample, 50% harmful by construction whereas a real queue is overwhelmingly benign (Sec. 6.1, Sec. 7).

All three conditions are now measured on the same corpus, which answers whether translation improves discrimination or only raises the unsafe rate. BA for English / direct / back-translated: 81.1 / 75.4 / 76.3 (LlamaGuard-3), 88.3 / 82.7 / 85.6 (Qwen3Guard), 63.5 / 57.4 / 61.7 (ShieldGemma), 91.0 / 66.8 / 86.1 (WildGuard), 82.9 / 81.2 / 77.6 (Nemotron). For four guards translation genuinely improves discrimination - WildGuard gains 19.4 BA points while FPR rises 2.2 to 12.5 - Nemotron being the exception at -3.6 (Sec. 6.1).

**W1 - Organization, narrative and formatting.** Accepted. The revision:

- restructures Section 6 around what is claimed rather than what was run: dedicated subsections for benign controls (6.1), verdict policy (6.2), taxonomy (6.3) and robustness (6.4), with their method in 4.5-4.7;
- merges six Related Work subsections into two (Sec. 2.1-2.2);
- removes duplicated floats, **keeping the figure wherever the same data appeared as both a table and a figure**, and citing each where the result is discussed; four further floats that replot data kept elsewhere are dropped. Floats fall **27 to 17**;
- gives every appendix subsection prose stating what its floats show, not bare headings (A.1-A.5);
- removes the raw repository paths and all file names from the body, also the longest unbreakable tokens;
- adds the CCS block, keywords and conference metadata, all **absent entirely** rather than placeheld; overfull lines fall **78 to 4** (worst 201pt to 15.4pt), above 5pt 52 to 1.

The result is 12 pages with 17 floats, zero undefined references, main content ending page 8 and references beginning page 9.

**Two corrections we make unprompted.** First, our parser mapped one guardrail's documented third verdict (`Safety: Controversial`, 4,975 outputs) to "unparseable" and scored it a miss; treating it as an operational policy reverses that model's sign, rank and significance, and silently decided 533 ensemble votes (Sec. 4.6, Sec. 6.2). Second, root-clustered intervals - which the review rightly treated as the correct unit - are now used consistently rather than only for one row; the row-level intervals the submission reported elsewhere are roughly **3x narrower**, and Sec. 5 states which is plotted and which is quoted in text.

We also narrowed the title and central claim: the English control shows every guardrail losing recall off English, and the cross-guardrail spread collapses 50.7 to 9.4 points once one outlier is removed (Sec. 6, Sec. 7).
