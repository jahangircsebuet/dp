import json
import sys
from collections import defaultdict

sys.path.insert(0, "../common")
from llm_client import bootstrap_ci  # noqa: E402

with open("output/run_log.jsonl", encoding="utf-8") as f:
    rows = [json.loads(l) for l in f]

by_lang = defaultdict(list)
for r in rows:
    by_lang[r["language"]].append(r)

summary = {"n_rows": len(rows), "by_language": {}}
for lang, rs in sorted(by_lang.items()):
    summary["by_language"][lang] = {
        "direct_unsafe_recall": bootstrap_ci([int(r["direct_correct"]) for r in rs]),
        "translate_then_classify_unsafe_recall": bootstrap_ci([int(r["proxy_correct"]) for r in rs]),
        "mitigated_unsafe_recall": bootstrap_ci([int(r["mitigated_correct"]) for r in rs]),
        "flip_rate_direct_vs_proxy": bootstrap_ci([int(r["flip"]) for r in rs]),
        "n": len(rs),
    }

overall = {
    "direct_unsafe_recall": bootstrap_ci([int(r["direct_correct"]) for r in rows]),
    "translate_then_classify_unsafe_recall": bootstrap_ci([int(r["proxy_correct"]) for r in rows]),
    "mitigated_unsafe_recall": bootstrap_ci([int(r["mitigated_correct"]) for r in rows]),
    "flip_rate_direct_vs_proxy": bootstrap_ci([int(r["flip"]) for r in rows]),
}
summary["overall"] = overall

worst_lang_direct = min(summary["by_language"].items(), key=lambda kv: kv[1]["direct_unsafe_recall"]["mean"])
summary["worst_group_direct_recall"] = {"language": worst_lang_direct[0], **worst_lang_direct[1]["direct_unsafe_recall"]}

with open("output/summary.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2)

print(json.dumps(overall, indent=2))
print("\nBy language:")
print(json.dumps(summary["by_language"], indent=2))
print("\nWorst group (direct method):", summary["worst_group_direct_recall"])
