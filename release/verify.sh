#!/usr/bin/env bash
# Package self-check: anonymity and absence of upstream prompt text.
set -euo pipefail
cd "$(dirname "$0")"
python3 - <<'EOF'
import json, os, re, sys
TEXT = {"prompt","text","translated","source_en","fwd_nllb","fwd_m2m",
        "prompt_translated_lang","prompt_back_to_original_lang"}
home = re.compile(r"/home/[A-Za-z0-9_.-]+/")
bad_text, bad_path = [], []
for root, dirs, files in os.walk("."):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    for f in files:
        p = os.path.join(root, f)
        if f.endswith(".jsonl"):
            try: d = json.loads(open(p, encoding="utf-8").readline())
            except Exception: d = {}
            if isinstance(d, dict) and TEXT & {k.lower() for k in d}:
                bad_text.append(p)
        if os.path.splitext(f)[1] in (".py",".sh",".md",".json",".jsonl",".csv",".tex",".log",".out"):
            try: s = open(p, encoding="utf-8", errors="ignore").read()
            except Exception: continue
            if home.search(s): bad_path.append(p)
print("prompt-text files:", len(bad_text), "| absolute-home paths:", len(bad_path))
sys.exit(1 if (bad_text or bad_path) else 0)
EOF
echo "Anonymity and data-hygiene checks passed."
echo "Run ./reproduce.sh to regenerate every offline-reproducible number."
