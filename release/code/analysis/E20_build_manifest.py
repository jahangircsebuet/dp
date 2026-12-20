#!/usr/bin/env python3
"""E20 -- build MANIFEST.json with real checksums and provenance."""
import sys, os, json, hashlib, subprocess, datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws

def sha(p, n=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        while (b := fh.read(n)):
            h.update(b)
    return h.hexdigest()

def rev(repo):
    """Resolved snapshot hash of a locally cached HF model, if present."""
    d = f"${HF_HOME}/hub/models--{repo.replace('/', '--')}/snapshots"
    if os.path.isdir(d):
        s = sorted(os.listdir(d))
        return s[0] if s else None
    return None

entries = []
for root, dirs, files in os.walk(mws.BASE):
    dirs[:] = [d for d in dirs if d not in {"__pycache__", ".venv-comet"}]
    for f in sorted(files):
        if f.endswith((".pyc", ".png")):
            continue
        p = os.path.join(root, f)
        entries.append({"path": os.path.relpath(p, mws.BASE),
                        "bytes": os.path.getsize(p), "sha256": sha(p)})

inputs = {}
for p, note in ((mws.PAIRS, "submitted paired corpus, 500 roots x 18 languages"),
                (mws.AEGIS_ROOTS, "AEGIS root metadata: English prompt, violated_categories, aegis_splits")):
    inputs[os.path.relpath(p, os.path.dirname(mws.PROJ)) if p.startswith(mws.PROJ) else p] = {
        "bytes": os.path.getsize(p), "sha256": sha(p), "note": note, "modified_by_this_work": False}
for m in mws.MODELS:
    for fn in ("run_log.jsonl", "run_log_english_baseline.jsonl"):
        p = os.path.join(mws.RUN, m, fn)
        if os.path.exists(p):
            inputs[os.path.relpath(p, mws.PROJ)] = {
                "bytes": os.path.getsize(p), "sha256": sha(p),
                "note": f"submitted {m} predictions", "modified_by_this_work": False}

manifest = {
  "name": "MultiWebSafe review-address analyses (Easy tasks E01-E20)",
  "generated_utc": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
  "scope": "Analyses of EXISTING submitted outputs plus newly computed "
           "translation-quality scores. No guardrail inference was re-run.",
  "git": {"commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=mws.PROJ,
                                   capture_output=True, text=True).stdout.strip(),
          "dirty": bool(subprocess.run(["git", "status", "--porcelain"], cwd=mws.PROJ,
                                       capture_output=True, text=True).stdout.strip())},
  "statistical_conventions": {
      "delta": "direct/native non-English recall minus back-translated English recall, pp",
      "resampling_unit": "root_id (all 18 languages and both conditions move together)",
      "bootstrap_draws": 2000, "interval": "95% percentile", "seed": 20271215,
      "recall_denominator": "rows with a recognised binary verdict in the condition; "
                            "coverage reported separately",
      "controversial": "a recognised verdict, never a parse failure; three "
                       "operational mappings reported (E04)"},
  "models_referenced": {
      "llamaguard3": {"repo": "meta-llama/Llama-Guard-3-8B", "snapshot": rev("meta-llama/Llama-Guard-3-8B"),
                      "raw_outputs_retained": False},
      "qwen3guard_gen": {"repo": "Qwen/Qwen3Guard-Gen-8B", "snapshot": rev("Qwen/Qwen3Guard-Gen-8B"),
                         "raw_outputs_retained": True},
      "shieldgemma": {"repo": "google/shieldgemma-2b", "snapshot": rev("google/shieldgemma-2b"),
                      "raw_outputs_retained": True},
      "wildguard": {"repo": "allenai/wildguard", "snapshot": rev("allenai/wildguard"),
                    "raw_outputs_retained": False},
      "nemotron": {"repo": "nvidia/llama-3.1-nemoguard-8b-content-safety",
                   "snapshot": rev("nvidia/llama-3.1-nemoguard-8b-content-safety"),
                   "raw_outputs_retained": False,
                   "note": "tokenizer is gated; could not be loaded locally for E12"}},
  "quality_metrics": {
      "cometkiwi": {"repo": "Unbabel/wmt22-cometkiwi-da",
                    "snapshot": rev("Unbabel/wmt22-cometkiwi-da"),
                    "package": "unbabel-comet 2.2.7",
                    "env": "${CONDA_ROOT}/envs/common",
                    "device": "GPU 2", "batch_size": 64,
                    "directions": ["forward EN->XX (reference-free)",
                                   "round-trip XX->EN (reference-free)"]},
      "bertscore": {"model": "xlm-roberta-large", "num_layers": 17,
                    "rescale_with_baseline": False,
                    "direction": "back-translated EN vs original EN"},
      "chrf": {"package": "sacrebleu 2.6.0", "variant": "CHRF default",
               "direction": "back-translated EN vs original EN"}},
  "known_gaps": [
      "Raw model outputs retained for only 2 of 5 guardrails; LlamaGuard-3, "
      "WildGuard and Nemotron cannot be re-parsed without rerunning inference.",
      "wildguard_chatfmt logs contain the string ERROR:RuntimeError with no "
      "exception text, traceback or HTTP status; reviewer question Q2 is "
      "unanswerable from retained data.",
      "No benign corpus exists, so FPR, specificity and balanced accuracy "
      "cannot be computed; all metrics here are recall.",
      "Nemotron tokenizer is gated; its context-overflow row in E12 is unresolved.",
      "COMETKiwi reliability on Amharic is unknown; E11 is PARTIAL pending "
      "human validation (H02).",
      "No human annotation of semantic or harmful-intent preservation exists."],
  "release_status": "NOT RELEASED. Contains AEGIS-derived harmful prompts. "
                    "Licensing, anonymisation and venue policy must be "
                    "checked before any upload.",
  "input_files_read_only": inputs,
  "generated_files": entries,
}
p = os.path.join(mws.BASE, "artifact", "MANIFEST.json")
json.dump(manifest, open(p, "w"), indent=2)
print(f"wrote {p}: {len(entries)} generated files, {len(inputs)} read-only inputs")
