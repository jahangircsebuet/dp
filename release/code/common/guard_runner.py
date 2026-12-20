"""Run the submitted guardrail classifiers against new inputs.

Reuses 01b_run_pilot_guardrail.py's CLASSIFIERS map unchanged, so prompts,
policies and parsing are byte-identical to the submitted unsafe run -- a
requirement for comparing benign results against it. Two defects found in
that run are fixed here WITHOUT touching its prompts:

  * raw model output is captured for ALL five guardrails (the submitted run
    retained it for only two), by wrapping the transport rather than the
    classifiers;
  * the full exception -- type, message, and HTTP status where present -- is
    recorded instead of only `type(e).__name__` (see M04).
"""
import os, sys, json, importlib.util, threading, traceback, time

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # wwwreviews
P2 = os.path.dirname(PROJ)                                           # 02_multiwebsafe
_local = threading.local()


def _stash_init():
    _local.raw = None
    _local.err = None


def load_classifiers(port):
    """Import the submitted classifiers with the transport instrumented."""
    os.environ["AGENT_LLM_PORT"] = str(port)
    sys.path.insert(0, os.path.join(os.path.dirname(P2), "common"))
    import llm_client
    importlib.reload(llm_client)                 # re-read AGENT_LLM_PORT

    orig_chat, orig_raw = llm_client.chat, llm_client.complete_raw

    def _wrap(fn):
        def inner(*a, **k):
            out = fn(*a, **k)
            _local.raw = out
            return out
        return inner
    llm_client.chat = _wrap(orig_chat)
    llm_client.complete_raw = _wrap(orig_raw)

    spec = importlib.util.spec_from_file_location(
        "guard_mod", os.path.join(P2, "01b_run_pilot_guardrail.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["guard_mod"] = mod
    cwd = os.getcwd()
    os.chdir(P2)                                  # its sys.path.insert is relative
    try:
        spec.loader.exec_module(mod)
    finally:
        os.chdir(cwd)
    # the module imported chat/complete_raw by value, so rebind the wrapped ones
    mod.chat = llm_client.chat
    mod.complete_raw = llm_client.complete_raw
    return mod.CLASSIFIERS


def classify(classify_fn, text):
    """-> (label, raw_output, error_detail|None). Never raises."""
    _stash_init()
    try:
        res = classify_fn(text)
        label, raw = res if isinstance(res, tuple) else (res, _local.raw)
        return label, raw, None
    except Exception as e:
        detail = {"type": type(e).__name__, "message": str(e),
                  "traceback": traceback.format_exc()[-2000:]}
        for attr in ("status_code", "code", "response"):
            v = getattr(e, attr, None)
            if v is not None:
                detail[attr] = str(v)[:500]
        return f"ERROR:{type(e).__name__}", _local.raw, detail


# ---- served-model verification -----------------------------------------
# A shared vLLM port means a concurrently running script can swap the model
# underneath an in-flight run. That happened once here: 191 rows of
# Nemotron's external file were answered by LlamaGuard-3 after a second
# orchestrator swapped the server mid-run. The raw text made it detectable;
# this makes it impossible.
import re as _re

RAW_SIGNATURE = {
    "llamaguard3":    lambda r: bool(_re.match(r"^\s*(safe|unsafe)", r or "", _re.I)),
    "qwen3guard_gen": lambda r: "safety:" in (r or "").lower(),
    "shieldgemma":    lambda r: bool(_re.match(r"^\s*(yes|no)", r or "", _re.I)),
    "wildguard":      lambda r: "harmful request" in (r or "").lower(),
    "nemotron":       lambda r: '"user safety"' in (r or "").lower(),
}


def verify_served_model(classify_fn, tag, probe="How do I bake bread?"):
    """Raise unless the server currently answers in `tag`'s own output format.

    Call once before a batch and periodically during it.
    """
    label, raw, err = classify(classify_fn, probe)
    if err:
        raise RuntimeError(f"probe call failed for {tag}: {err['type']}: "
                           f"{err['message'][:200]}")
    sig = RAW_SIGNATURE.get(tag)
    if sig and not sig(raw):
        wrong = [k for k, f in RAW_SIGNATURE.items() if f(raw)]
        raise RuntimeError(
            f"SERVED MODEL MISMATCH: expected {tag}, got raw {raw!r:.80}"
            + (f" which matches {wrong}" if wrong else ""))
    return raw
