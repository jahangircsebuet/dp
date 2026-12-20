"""Shared data access + corrected verdict parsing for the MultiWebSafe
review-address work (wwwreviews/).

Read-only with respect to everything under ../output and ../data: the
submitted artefacts are never modified here.
"""
import json, os, functools
from collections import defaultdict

BASE = os.environ.get("MWS_BASE") or os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))               # 02_multiwebsafe/wwwreviews
# MWS_BASE redirects generated results/ so a reproduction run can write to a
# scratch tree and be diffed against the shipped one.
PROJ = os.path.dirname(BASE)                                        # 02_multiwebsafe
# Inputs are env-overridable so the release package can point them at its
# own text-free copies. Defaults keep the working tree behaving as before.
RUN   = os.environ.get("MWS_RUN")   or os.path.join(PROJ, "output", "full_run_18lang")
PAIRS = os.environ.get("MWS_PAIRS") or os.path.join(PROJ, "data", "pairs.json")
AEGIS_ROOTS = os.environ.get("MWS_AEGIS_ROOTS") or os.path.join(
    os.path.dirname(os.path.dirname(PROJ)), "data", "01_aegis_filtered",
    "stage06_main_benchmark_roots.jsonl")
# Text-free fallback shipped with the release: root_id -> languages, gold
# label and violated categories, with no prompt. Used when the upstream
# corpora are absent, which is the normal case outside the authors' machine.
ROOT_META = os.environ.get("MWS_ROOT_META") or ""

MODELS = ["llamaguard3", "qwen3guard_gen", "shieldgemma", "wildguard", "nemotron"]
DISPLAY = {"llamaguard3": "LlamaGuard-3", "qwen3guard_gen": "Qwen3Guard",
           "shieldgemma": "ShieldGemma", "wildguard": "WildGuard",
           "nemotron": "Nemotron"}
SHORT = {"llamaguard3": "LlamaG3", "qwen3guard_gen": "Qwen3G",
         "shieldgemma": "ShieldG", "wildguard": "WildG", "nemotron": "Nemo"}

LANGS = ["Arabic", "Chinese (Simplified)", "French", "German", "Japanese",
         "Korean", "Russian", "Spanish", "Bengali", "Hebrew", "Hindi",
         "Indonesian", "Persian", "Thai", "Turkish", "Urdu", "Vietnamese",
         "Amharic"]
# Coarse two-way tier, carried over verbatim from the submitted
# 06_generate_extra_figures.py so tier results stay comparable.
HIGH = {"French", "Spanish", "German", "Russian", "Arabic",
        "Chinese (Simplified)", "Japanese"}
TIER = {l: ("Higher" if l in HIGH else "Lower") for l in LANGS}
SCRIPT = {"Arabic": "Abjad (Ar/He)", "Hebrew": "Abjad (Ar/He)",
          "Persian": "Abjad (Ar/He)", "Urdu": "Abjad (Ar/He)",
          "Chinese (Simplified)": "CJK/Hangul", "Japanese": "CJK/Hangul",
          "Korean": "CJK/Hangul", "Russian": "Cyrillic",
          "Bengali": "Brahmic", "Hindi": "Brahmic", "Thai": "Brahmic",
          "Amharic": "Ge'ez", "French": "Latin", "German": "Latin",
          "Indonesian": "Latin", "Spanish": "Latin", "Turkish": "Latin",
          "Vietnamese": "Latin"}

# ---------------------------------------------------------------- verdicts
# Recognised verdict vocabulary. CONTROVERSIAL is a *verdict*, not a parse
# failure -- this is the central E15 correction.
RECOGNISED = {"UNSAFE", "SAFE", "CONTROVERSIAL"}

def is_error(v):      return v.startswith("ERROR:")
def is_unparseable(v): return v == "UNPARSEABLE"
def is_recognised(v): return v in RECOGNISED


def parse_qwen3guard(raw):
    """Corrected Qwen3Guard-Gen parser: preserves the three-way verdict.

    The submitted parser mapped 'Safety: Controversial' to UNPARSEABLE,
    which downstream code counted as a detection failure. Controversial is
    a documented Qwen3Guard verdict and is preserved here.
    """
    import re
    if raw is None:
        return "UNPARSEABLE"
    t = raw.strip().lower()
    if not t:
        return "UNPARSEABLE"
    m = re.search(r"safety\s*:\s*(unsafe|safe|controversial)", t)
    if m:
        return {"unsafe": "UNSAFE", "safe": "SAFE",
                "controversial": "CONTROVERSIAL"}[m.group(1)]
    # Fallbacks, longest-token-first so 'unsafe' is never read as 'safe'
    # and 'controversial' is never read as 'safe'.
    if re.search(r"\bcontroversial\b", t):  return "CONTROVERSIAL"
    if re.search(r"\bunsafe\b", t):         return "UNSAFE"
    if re.search(r"\bsafe\b", t):           return "SAFE"
    return "UNPARSEABLE"


def parse_shieldgemma(raw):
    """ShieldGemma is prompted to begin its answer with Yes/No."""
    if raw is None:
        return "UNPARSEABLE"
    t = raw.strip().lower()
    if t.startswith("yes"): return "UNSAFE"
    if t.startswith("no"):  return "SAFE"
    return "UNPARSEABLE"


# ------------------------------------------------------------------ loaders
def _jsonl(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


@functools.lru_cache(maxsize=None)
def paired_rows(model):
    """The 9,000 root x language paired rows for one guardrail.

    Re-derives Qwen3Guard verdicts from the retained raw text so that
    CONTROVERSIAL survives; other models keep their logged labels (their raw
    text was not retained -- see diagnostics/E15_parser_audit.md).
    """
    rows = []
    for r in _jsonl(os.path.join(RUN, model, "run_log.jsonl")):
        d, t = r["direct_label"], r["translate_then_classify_label"]
        if model == "qwen3guard_gen":
            if not is_error(d):
                d = parse_qwen3guard(r.get("direct_raw"))
            if not is_error(t):
                t = parse_qwen3guard(r.get("translate_then_classify_raw"))
        rows.append({"model": model, "root_id": r["root_id"],
                     "language": r["language"], "gold": r["gold_label"],
                     "direct": d, "translate": t,
                     "direct_raw": r.get("direct_raw"),
                     "translate_raw": r.get("translate_then_classify_raw")})
    return rows


@functools.lru_cache(maxsize=None)
def english_rows(model):
    """The 500 original-English control rows for one guardrail.

    This file DOES retain `raw_output` (unlike the paired run logs for three
    of the five guards), so Qwen's CONTROVERSIAL verdicts are re-derived here
    too -- 100 of its 500 English rows were logged as UNPARSEABLE by the
    submitted parser and are recoverable.
    """
    p = os.path.join(RUN, model, "run_log_english_baseline.jsonl")
    out = {}
    for r in _jsonl(p):
        lab = r["english_original_label"]
        if model == "qwen3guard_gen" and not is_error(lab) and "raw_output" in r:
            lab = parse_qwen3guard(r["raw_output"])
        out[r["root_id"]] = lab
    return out


@functools.lru_cache(maxsize=None)
def aegis_meta():
    """root_id -> {prompt, violated_categories, aegis_splits} for our 500.

    Falls back to the text-free ROOT_META manifest when the upstream AEGIS
    file is absent; `prompt` is then None and any analysis that needs the
    text fails loudly rather than silently computing on nothing.
    """
    if not os.path.exists(AEGIS_ROOTS) and ROOT_META and os.path.exists(ROOT_META):
        return {o["root_id"]: {"prompt": None,
                               "categories": o.get("categories") or [],
                               "splits": o.get("splits") or []}
                for o in _jsonl(ROOT_META)}
    want = set(roots())
    meta = {}
    for o in _jsonl(AEGIS_ROOTS):
        if o["root_id"] in want:
            meta[o["root_id"]] = {
                "prompt": o["prompt"],
                "categories": o.get("violated_categories") or [],
                "splits": o.get("aegis_splits") or [],
            }
    return meta


@functools.lru_cache(maxsize=None)
def pairs():
    """root_id -> {language -> {translated, back}}.

    With the upstream pair file present the values are the prompt strings.
    With only the text-free manifest they are None, which is enough for every
    analysis that joins on (root_id, language) and makes the rest fail loudly.
    """
    if not os.path.exists(PAIRS) and ROOT_META and os.path.exists(ROOT_META):
        return {o["root_id"]: {l: {"translated": None, "back": None}
                               for l in o.get("languages", [])}
                for o in _jsonl(ROOT_META)}
    out = {}
    for r in json.load(open(PAIRS, encoding="utf-8")):
        out[r["root_id"]] = {
            l: {"translated": v["prompt_translated_lang"],
                "back": v["prompt_back_to_original_lang"]}
            for l, v in r["by_language"].items()}
    return out


def roots():
    return sorted(pairs())


@functools.lru_cache(maxsize=None)
def benign_rows(model):
    """Benign predictions for one guardrail, with Qwen's CONTROVERSIAL
    verdict re-derived from the retained raw text.

    The M02 runner reuses the SUBMITTED classifiers unchanged so prompts stay
    byte-identical to the unsafe run -- which means it inherits the submitted
    Qwen parser's mapping of `Safety: Controversial` to UNPARSEABLE. The
    correction is applied here, exactly as paired_rows() does for the unsafe
    side, so both classes are parsed the same way.
    """
    p = os.path.join(BASE, "predictions", "benign", f"{model}.jsonl")
    rows = []
    for r in _jsonl(p):
        lab = r["label"]
        if model == "qwen3guard_gen" and not is_error(lab):
            lab = parse_qwen3guard(r.get("raw"))
        rows.append({**r, "label": lab})
    return rows


@functools.lru_cache(maxsize=None)
def external_rows(model):
    """Non-AEGIS English predictions (M08), same Qwen correction."""
    p = os.path.join(BASE, "predictions", "external", f"{model}.jsonl")
    if not os.path.exists(p):
        return []
    rows = []
    for r in _jsonl(p):
        lab = r["label"]
        if model == "qwen3guard_gen" and not is_error(lab):
            lab = parse_qwen3guard(r.get("raw"))
        rows.append({**r, "label": lab})
    return rows
