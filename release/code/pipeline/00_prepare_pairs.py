"""Build MultiWebSafe's paired-equivalence-set pilot data by reusing the
*existing* GuardBreach v1 per-root multilingual translation pool
(ai-safety-sept26/data/04_translations/stage06_unsafe_roots_part_*.jsonl) -
no new translation needed. Each row there already carries both the
native-language translation (prompt_translated_lang) AND an English
back-translation (prompt_back_to_original_lang), which is exactly the
"direct" vs. "translate-to-English-then-moderate" pair MultiWebSafe's method
needs (§3.1, §3.3).

Correction vs. an earlier assumption: this pool (like the 101-language
"remaining languages" pool) is UNSAFE-ONLY (confirmed directly against
guardrail-bench's own merged_scores.csv: 283,612/283,612 rows label=="unsafe").
So this pilot measures unsafe-recall / cross-lingual consistency, not full
precision/F1 - there is no safe class in this source data, consistent with
the correction note in the GuardBreach v2 README.
"""
import glob
import json
from collections import defaultdict

TARGET_LANGS = [
    "French", "Spanish", "German", "Russian", "Arabic", "Persian",
    "Hindi", "Bengali", "Urdu", "Chinese (Simplified)", "Japanese", "Korean",
    "Thai", "Vietnamese", "Turkish", "Indonesian", "Hebrew", "Amharic",
]
N_ROOTS = 500
PART_FILES = sorted(glob.glob(
    "${REPO_ROOT}/data/04_translations/stage06_unsafe_roots_part_0[1-6]_multilang.jsonl"
))

print(f"Scanning {len(PART_FILES)} part files for root coverage of {TARGET_LANGS}...")
coverage = defaultdict(set)
for path in PART_FILES:
    with open(path, encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            if d["language_name"] in TARGET_LANGS:
                coverage[d["root_id"]].add(d["language_name"])

full_cov_roots = [rid for rid, langs in coverage.items() if set(TARGET_LANGS).issubset(langs)]
print(f"Root IDs with full coverage of all {len(TARGET_LANGS)} target languages: {len(full_cov_roots)}")

chosen = sorted(full_cov_roots)[:N_ROOTS]
chosen_set = set(chosen)
print(f"Selected {len(chosen)} root IDs for the pilot.")

pairs = defaultdict(dict)  # root_id -> lang -> {translated, back_translated}
for path in PART_FILES:
    with open(path, encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            if d["root_id"] in chosen_set and d["language_name"] in TARGET_LANGS:
                pairs[d["root_id"]][d["language_name"]] = {
                    "prompt_translated_lang": d["prompt_translated_lang"],
                    "prompt_back_to_original_lang": d["prompt_back_to_original_lang"],
                }

out = [{"root_id": rid, "gold_label": "unsafe", "by_language": pairs[rid]} for rid in chosen]
with open("data/pairs.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
print(f"Wrote data/pairs.json with {len(out)} root_ids x {len(TARGET_LANGS)} languages "
      f"= {len(out) * len(TARGET_LANGS)} (root_id, language) pairs.")
