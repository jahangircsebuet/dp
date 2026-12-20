#!/usr/bin/env python3
"""H05 (step 1) -- translate the non-AEGIS corpus into all 18 languages.

M08 showed every guardrail scores higher on AdvBench/HarmBench English than
on AEGIS English. The open question is whether the TRANSLATION effects
reported on AEGIS reproduce on a corpus of different provenance, or whether
they are a property of AEGIS text. That needs the external prompts in the
same 18 languages.

Uses the same canonical NLLB pipeline as the unsafe and benign corpora, so
the only thing that changes across the three corpora is the source text.
"""
import sys, os, json, importlib.util
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws

CANON = ("${REPO_ROOT}/"
         "src/04_translate/00_translate_multilingual_jsonl.py")
spec = importlib.util.spec_from_file_location("canon_translate", CANON)
canon = importlib.util.module_from_spec(spec)
sys.modules["canon_translate"] = canon
spec.loader.exec_module(canon)

SRC = os.path.join(mws.BASE, "data", "external_unsafe_en.jsonl")
OUT = os.path.join(mws.BASE, "data", "external_translations.jsonl")
n = sum(1 for _ in open(SRC, encoding="utf-8"))
print(f"translating {n} external roots x {len(mws.LANGS)} languages "
      f"= {n*len(mws.LANGS)} pairs")

stats = canon.translate_languages(
    source_path=SRC, translation_jsonl=OUT, languages=mws.LANGS,
    lang_name_to_code=canon.LANG_NAME_TO_CODE,
    model_name="facebook/nllb-200-3.3B",
    gpu_device=0, batch_size=64, sent_batch_size=32)
print("stats:", stats)
