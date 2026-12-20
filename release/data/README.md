# Data in this package

**No upstream prompt text is redistributed here.** The corpora are third-party
releases under their own licences:

| Corpus | Used for | Obtain from |
|---|---|---|
| AEGIS / AEGIS 2.0 | the 500 unsafe roots and 250 benign roots | NVIDIA, upstream release |
| XSTest | 250 benign "looks unsafe but is not" prompts | the XSTest authors |
| AdvBench, HarmBench | the 394-prompt external corpus | the respective authors |

What this package ships instead:

* `manifests/unsafe_roots.jsonl` - the 500 `root_id`s, gold labels and the 18
  languages each covers. Join on `root_id` to rebuild the prompts.
* `cards/` - dataset cards recording provenance, counts and exclusions.
* `human_validation/` - the rubric and sampling audit for the 350-item
  bilingual study. **The study has not been run; no annotations exist.**
* every per-row prediction in `../predictions/`, carrying `root_id`,
  `language`, `condition`, `gold_label`, the guardrail's `label` and its raw
  verdict string - but no prompt.

Prompt-text fields are stripped on copy at every nesting depth by
`code/analysis/build_release.py`; `verify.sh` re-checks the tree. Translations
were produced with `facebook/nllb-200-3.3B` and `m2m100_1.2B`; regenerate them
with `code/pipeline/` once the upstream prompts are in place.
