#!/usr/bin/env python3
"""H07 (step 2) -- the fourth crossed cell: back-translate the m2m100 forward
output into English with NLLB.

Completes the 2x2 forward x backward factorial. Reuses the project's
canonical NLLB loader so the back-translation is produced by exactly the same
model and settings as the submitted pipeline.
"""
import sys, os, json, time, importlib.util
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws
import torch

# Same cuDNN SDPA mismatch that broke M05 on this host. The fix was applied
# to M05 and H03a but missed here, which cost the fourth crossed cell on the
# first pass.
torch.backends.cuda.enable_cudnn_sdp(False)

CANON = ("${REPO_ROOT}/"
         "src/04_translate/00_translate_multilingual_jsonl.py")
spec = importlib.util.spec_from_file_location("canon_translate", CANON)
canon = importlib.util.module_from_spec(spec)
sys.modules["canon_translate"] = canon
spec.loader.exec_module(canon)

IN = os.path.join(mws.BASE, "data", "h03_crossed_translations.jsonl")
OUT = os.path.join(mws.BASE, "data", "h07_back_nllb_of_m2m.jsonl")
BATCH = 24

rows = [json.loads(l) for l in open(IN, encoding="utf-8")]
done = set()
if os.path.exists(OUT):
    for l in open(OUT, encoding="utf-8"):
        try:
            d = json.loads(l); done.add((d["root_id"], d["language"]))
        except Exception: pass
todo = [r for r in rows if (r["root_id"], r["language"]) not in done]
print(f"{len(rows)} rows, {len(todo)} to back-translate with NLLB")
if not todo:
    sys.exit(0)

from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
print("loading facebook/nllb-200-3.3B ...")
tok = AutoTokenizer.from_pretrained("facebook/nllb-200-3.3B", local_files_only=True)
model = AutoModelForSeq2SeqLM.from_pretrained(
    "facebook/nllb-200-3.3B", local_files_only=True,
    dtype=torch.float16).to("cuda").eval()
EN = "eng_Latn"
CODE = {l: canon.LANG_NAME_TO_CODE[l] for l in {r["language"] for r in rows}}
print("language codes:", CODE)

fh = open(OUT, "a", encoding="utf-8")
t0 = time.time()
for lang in sorted({r["language"] for r in todo}):
    sub = [r for r in todo if r["language"] == lang]
    tok.src_lang = CODE[lang]
    outs = []
    for i in range(0, len(sub), BATCH):
        ch = [r["fwd_m2m"] for r in sub[i:i + BATCH]]
        enc = tok(ch, return_tensors="pt", padding=True, truncation=True,
                  max_length=384).to(model.device)
        with torch.no_grad():
            g = model.generate(**enc, max_new_tokens=384, num_beams=4,
                               forced_bos_token_id=tok.convert_tokens_to_ids(EN))
        outs.extend(tok.batch_decode(g, skip_special_tokens=True))
    for r, o in zip(sub, outs):
        fh.write(json.dumps({"root_id": r["root_id"], "language": lang,
                             "back_nllb_of_m2m": o}, ensure_ascii=False) + "\n")
    fh.flush()
    print(f"  [{time.time()-t0:6.0f}s] {lang}: {len(sub)} done", flush=True)
fh.close()
print(f"wrote {OUT}")
