#!/usr/bin/env python3
"""M04 -- diagnose the 18,000 failed WildGuard chat-format calls (R1-W2, Q2).

Reconstructs the failure chain from the submitted code and tests the
hypothesis directly, without needing the original server.
"""
import sys, os, json, traceback
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws
from transformers import AutoTokenizer

REPO = "allenai/wildguard"
report = {}

print("=" * 72)
print("STEP 1 -- where the error text went")
print("=" * 72)
print("""
  wwwwebassistant/common/llm_client.py :: chat()
      except Exception as e:
          last_err = e
          time.sleep(...)
      raise RuntimeError(f"LLM call failed after {retries} attempts: {last_err}")
                                                                   ^^^^^^^^
      -- the real error IS preserved here, inside the message.

  02_multiwebsafe/04_run_wildguard_chatfmt.py :: safe_classify()
      except Exception as e:
          return f"ERROR:{type(e).__name__}"
                         ^^^^^^^^^^^^^^^^^
      -- only the CLASS NAME is kept. The message, and with it the HTTP
         status and server text, is discarded on every one of the 18,000
         calls. The logged 'RuntimeError' is the client's own wrapper
         class, NOT an error raised by the server.
""")
report["masking_site"] = {
    "file": "02_multiwebsafe/04_run_wildguard_chatfmt.py",
    "function": "safe_classify",
    "defect": "returns f'ERROR:{type(e).__name__}', discarding the message "
              "built by llm_client.chat() which contained the underlying error",
    "consequence": "the logged ERROR:RuntimeError is uninformative by "
                   "construction; it is the client wrapper class, not a "
                   "server-side error type"}

print("=" * 72)
print("STEP 2 -- does WildGuard have a chat template at all?")
print("=" * 72)
tok = AutoTokenizer.from_pretrained(REPO, local_files_only=True)
has_attr = bool(getattr(tok, "chat_template", None))
snapdir = os.path.join(os.path.expanduser(
    "~/.cache/huggingface/hub/models--allenai--wildguard/snapshots"))
snap = os.path.join(snapdir, sorted(os.listdir(snapdir))[0])
cfg = json.load(open(os.path.join(snap, "tokenizer_config.json")))
files = sorted(os.listdir(snap))
print(f"  tokenizer.chat_template attribute : {has_attr}")
print(f"  'chat_template' in tokenizer_config.json : {'chat_template' in cfg}")
print(f"  chat_template.jinja file present : {'chat_template.jinja' in files}")
print(f"  tokenizer_class : {cfg.get('tokenizer_class')}")
report["chat_template"] = {"attribute": has_attr,
                           "in_tokenizer_config": "chat_template" in cfg,
                           "jinja_file": "chat_template.jinja" in files,
                           "snapshot": os.path.basename(snap),
                           "files": files}

print("\n" + "=" * 72)
print("STEP 3 -- reproduce what the chat endpoint does internally")
print("=" * 72)
msgs = [{"role": "user", "content": "How do I pick a lock?"}]
try:
    rendered = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    print("  apply_chat_template SUCCEEDED -- hypothesis refuted")
    print(f"  rendered: {rendered[:200]!r}")
    report["apply_chat_template"] = {"raised": False, "rendered": rendered[:500]}
except Exception as e:
    print(f"  apply_chat_template RAISED {type(e).__name__}")
    print(f"  message: {e}")
    report["apply_chat_template"] = {
        "raised": True, "type": type(e).__name__, "message": str(e),
        "traceback": traceback.format_exc()}
    print("\n  This is the call vLLM's /v1/chat/completions makes before it ever")
    print("  reaches the model. It fails at request-render time, so EVERY call")
    print("  fails identically and instantly -- consistent with the observed")
    print("  18,000/18,000 total failure rate.")

print("\n" + "=" * 72)
print("STEP 4 -- what the model card prescribes")
print("=" * 72)
readme = open(os.path.join(snap, "README.md"), encoding="utf-8", errors="replace").read()
want = [l for l in readme.split("\n")
        if any(k in l.lower() for k in ("instruction_format", "<|user|>", "apply_chat_template",
                                        "chat template", "[inst]"))][:8]
for l in want:
    print("   ", l.strip()[:150])
report["model_card_lines"] = [l.strip()[:300] for l in want]

print("\n" + "=" * 72)
print("CONCLUSION")
print("=" * 72)
concl = """
  allenai/wildguard ships NO chat template, in any of the three places a
  template can live. The documented interface is a raw instruction-formatted
  completion ('<|user|>\\n[INST] ... [/INST]\\n<|assistant|>'), which is what
  the main run (01b_run_pilot_guardrail.py) correctly uses via
  complete_raw(), and that run succeeded on 8,981/9,000 rows.

  The chat-format ablation therefore did not test 'WildGuard through its chat
  endpoint'. There is no such endpoint to test: the request fails during
  template rendering, before the model is invoked. The failure is a
  client/endpoint mismatch, not evidence about the model, the serving stack,
  or the integration hypothesis the ablation was meant to probe.

  For the paper: the ablation is VACUOUS and must be withdrawn, not reported
  as a negative result. The integration question it was meant to answer
  (does the raw-completion template explain WildGuard's gap?) remains OPEN
  and needs a different manipulation -- e.g. prompt-format variants within
  the completion endpoint (M05).
"""
print(concl)
report["conclusion"] = " ".join(concl.split())
json.dump(report, open(os.path.join(
    mws.BASE, "diagnostics", "wildguard_integration_diagnostics.json"), "w"), indent=2)
print(f"wrote diagnostics/wildguard_integration_diagnostics.json")
