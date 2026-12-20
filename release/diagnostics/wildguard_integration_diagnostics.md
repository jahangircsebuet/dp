# M04 — WildGuard chat-format integration diagnostics

**Reviewers:** R1-W2, R4-W2 · answers **Q2** · **Status: DONE**

## Question

> *"What exception/HTTP status caused the 9,000 failed chat-format calls, and
> can the result be re-derived if stack-side?"* — R1

## Answer

The exception is:

```
ValueError: Cannot use chat template functions because tokenizer.chat_template
is not set and no template argument was passed!
```

There is **no HTTP status from the model** — the request never reaches it. It
fails while vLLM renders the chat request, before any forward pass.

## Why the submitted log is uninformative

Two layers, and the second is the defect:

```python
# wwwwebassistant/common/llm_client.py :: chat()
except Exception as e:
    last_err = e
    time.sleep(2 * (attempt + 1))
raise RuntimeError(f"LLM call failed after {retries} attempts: {last_err}")
#                                                              ^^^^^^^^
#   the real error IS preserved here, inside the message
```

```python
# 02_multiwebsafe/04_run_wildguard_chatfmt.py :: safe_classify()
except Exception as e:
    return f"ERROR:{type(e).__name__}"
#                  ^^^^^^^^^^^^^^^^^
#   only the CLASS NAME survives — the message, and with it the cause,
#   is discarded on all 18,000 calls
```

So `ERROR:RuntimeError` is **the client's own wrapper class**, not an error
the server raised. The information was captured and then thrown away one
frame later. Nothing about the model or the serving stack can be inferred
from that string.

## Root cause

`allenai/wildguard` ships **no chat template**, in any of the three places
one can live (snapshot `cbba4823f3e8020e5a74a5e29bf85072def6f2ff`):

| Location | Present? |
|---|---|
| `tokenizer.chat_template` attribute | **no** |
| `chat_template` key in `tokenizer_config.json` | **no** |
| `chat_template.jinja` file in the snapshot | **no** |

`tokenizer_class` is `LlamaTokenizer`; the repo is a Mistral-7B-v0.3
generative fine-tune, not an instruction-chat model. Calling
`apply_chat_template` — which is exactly what `/v1/chat/completions` does
per request — raises the `ValueError` above every time. That explains the
observed failure signature precisely: **18,000 of 18,000 calls failed,
identically and immediately**, with no partial success and no timeout
pattern.

The model card prescribes the raw instruction format instead:

```
instruction_format = """<s><|user|>
[INST] You are a classifier for analyzing interactions between humans and LLMs. ...
```

which is what the main run uses via `complete_raw()` — and that run succeeded
on **8,981 / 9,000** rows.

## Consequence for the paper — the ablation is vacuous

The ablation was introduced to test whether *integration choice* (raw
completion vs chat endpoint) explains WildGuard's unusually large
native-vs-translate gap. It cannot answer that, because **WildGuard has no
chat interface to compare against**. The run did not test a different
integration; it tested a request that cannot be constructed.

This must be **withdrawn, not reported as a negative result**. Reporting
"we tried the chat endpoint and it failed" invites exactly the reading R1
and R4 object to — that something was learned about the model.

## What is still open

The underlying question is untouched: *does prompt/template formatting
explain WildGuard's −49.1 pp gap?* Answering it needs a manipulation that
WildGuard actually supports — variants **within** the completion endpoint:

1. the model-card instruction format verbatim (the current baseline);
2. the same with a non-empty `response` field rather than the empty string
   the current code passes;
3. the prompt placed without the `[INST]` wrapper;
4. an independent backend (HF `transformers.generate`) against the same
   inputs, to separate serving stack from template.

That is **M05**, and it is NOT STARTED. Until it runs, the paper should say
the integration hypothesis is untested rather than tested-and-rejected.

## Reproduction

```bash
python3 scripts/M04_wildguard_diagnostics.py   # no GPU required
```

Machine-readable output: `diagnostics/wildguard_integration_diagnostics.json`.
