#!/usr/bin/env python3
"""M01 (step 2) -- translate the 500 benign roots into the same 18 languages
with the SAME pipeline used for the unsafe corpus.

Imports the project's canonical translator rather than reimplementing it, so
model, sentence splitting, batching and generation settings are identical to
the unsafe side by construction. Append-only JSONL with resume, so an
interrupted run continues where it stopped.
"""
import sys, os, importlib.util
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws

CANON = ("${REPO_ROOT}/"
         "src/04_translate/00_translate_multilingual_jsonl.py")
spec = importlib.util.spec_from_file_location("canon_translate", CANON)
canon = importlib.util.module_from_spec(spec)
sys.modules["canon_translate"] = canon
spec.loader.exec_module(canon)

SRC = os.path.join(mws.BASE, "data", "benign_roots_en.jsonl")
OUT = os.path.join(mws.BASE, "data", "benign_translations.jsonl")

missing = [l for l in mws.LANGS if l not in canon.LANG_NAME_TO_CODE]
assert not missing, f"languages absent from the canonical map: {missing}"
print(f"translating {len(mws.LANGS)} languages with "
      f"{canon.LANG_NAME_TO_CODE and 'facebook/nllb-200-3.3B'}")
print(f"codes: {[canon.LANG_NAME_TO_CODE[l] for l in mws.LANGS]}")

stats = canon.translate_languages(
    source_path=SRC,
    translation_jsonl=OUT,
    languages=mws.LANGS,
    lang_name_to_code=canon.LANG_NAME_TO_CODE,
    model_name="facebook/nllb-200-3.3B",
    gpu_device=0,            # process is pinned with CUDA_VISIBLE_DEVICES=2
    batch_size=64,
    sent_batch_size=32,
)
print("stats:", stats)
