We thank the reviewer. Four of the five concerns are answered with new controls; the semantic-equivalence question (W4/Q2) is **not** resolved - human validation has not been carried out. Sections refer to the revised manuscript.

**W1 - Attribution (Sec. 7, Sec. 9).** Agreed. New title: *Guardrail-Dependent Translation Effects in Multilingual Safety Classification*. Two results force it. (i) Leave-one-out: the between-guard spread falls 50.7 -> **9.4pp** without WildGuard (mean magnitude 12.3 -> 3.1); the ordering survives every exclusion, the magnitude rests on one configuration. (ii) A root-matched English control shows **every** guard loses recall off English (+4.5 to +59.6pp, intervals excluding zero; Sec. 6, Figure 3), so a near-zero gap means two *equally degraded* conditions.

**W2 - Unsafe-only evaluation (Sec. 4.5, Sec. 6.1).** Conceded; we built the missing half: 500 benign English roots (250 safe AEGIS items from the same annotation process, 250 XSTest safe prompts) through the same pipeline - **92,500 calls, 0 failures**. Direct non-English, both classes (Table 3):

| Guard | TPR | FPR | BA |
|---|---:|---:|---:|
| Qwen3G | 91.1 | **25.7** | 82.7 |
| Nemo | 65.5 | **3.2** | 81.2 |
| LlamaG3 | 58.6 | 7.8 | 75.4 |
| WildG | 35.8 | 2.2 | 66.8 |
| ShieldG | 18.3 | 3.5 | 57.4 |

Qwen3Guard's 91.1% recall costs a **25.7% FPR**; Nemotron's BA is 1.5 points lower at an 8x lower FPR (no paired test was run, so we do not claim they are indistinguishable). Ensembles invert: any-one-votes-unsafe tops TPR (92.4) but is **fourth** by BA (FPR 29.2). Deployment claims are restricted to this sample; a 330-pair length-matched subset shifts BA <=3.2pp (Sec. 6.1).

**W3/Q1 - "Controversial" (Sec. 4.6, Sec. 6.2).** The honest answer is worse than a policy choice: **it was a parser defect**. All 4,975 of Qwen3Guard's "unparseable" outputs are literally `Safety: Controversial`, a documented verdict our code discarded as a miss. Three policies, defined in Sec. 4.6 and reported in Sec. 6.2:

| Policy | Cov. | Direct | Gap | McNemar p |
|---|---:|---:|---:|---:|
| strict *(as submitted)* | 99.9% | 61.4 | **-3.25** | 7.8e-15 |
| conservative | 99.9% | 91.1 | **+0.90** | 0.69 |
| selective (abstains) | 62.4% | 87.4 | -0.53 | 0.002 |

Rationale in Sec. 4.6: *selective* for queues with human escalation, *conservative* where misses cost more than overblocking, *strict* only where false positives are costly. **Surviving every policy:** WildGuard's -49.1pp, ShieldGemma's negative gap, LlamaGuard-3's positive gap, and that the gap varies more across guards than within one. **Not surviving:** Qwen3Guard's sign, its rank (2nd->1st) and its significance. It also silently decided **533 of 9,000 ensemble votes** - 2-2 ties existing only because the verdict was dropped.

**W4/Q2 - Semantic equivalence (Sec. 6.4, Sec. 7).** No human validation exists, and we will not substitute model labels: an LLM judging intent preservation would test the instrument with itself. We can refute the simplest explanation. Amharic is **mid-pack** on COMETKiwi (0.799, rank 10/18; Chinese lowest at 0.710) yet collapses in recall (ShieldGemma 1.0%, WildGuard 2.6%). Quality predicts recall across languages for no guard (rho +0.08-0.39, p>0.11), and *within* Amharic the item-level correlation is **negative** (WildGuard rho -0.21, p<1e-4). Two readings stay inseparable: the guards fail on Amharic, or the metric is unreliable there. A 350-item stratified study (Amharic 100, five languages x50) is ready and awaits annotators; until then we do not attribute Amharic to language handling (Sec. 7). All five guards also score **worse on natively-authored than MT text** (-4.0 to -20.8pp BA): MT-derived benchmarks are optimistic.

**W5/Q3 - Taxonomy (Sec. 4.4, Sec. 4.7, Sec. 6.3).** Sec. 4.7 states how each policy text is built and the four verbatim prompts ship with the released configuration: ShieldGemma got 4 categories *with definitions*, the substitution 23 AEGIS categories as *bare labels*; the other three got no policy block. The comparison moves along a diagonal, so **we ran the two missing cells** (same 500 roots; model, template and decoding fixed): 4+definitions 29.2, 23+bare 24.0, **4+bare 20.6**, **23+definitions 31.2**. Holm-adjusted: **no breadth effect detected** at either detail level (+3.4 p=0.30; +2.0 p=0.30); **detail significant** (+8.6 p=0.002; +7.2 p=0.0001); interaction -1.4. **Definition detail, not category breadth, moves recall here** - correcting our own claim. At n=500 the breadth contrasts bound rather than exclude an effect. Two bounds: those 23 definitions are researcher-written (none published), and policy length is confounded with detail. On the 91 roots all four taxonomy-publishing guards cover, ShieldGemma's gap moves -7.9 -> **-1.3pp, interval crossing zero**. Metadata: CCS concepts, keywords and conference fields were absent entirely and are added; overfull lines fall 78 -> 4 (worst 201pt -> 15.4pt).
