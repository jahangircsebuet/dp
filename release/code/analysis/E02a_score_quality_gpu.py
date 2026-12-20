#!/usr/bin/env python3
"""E02/E03 step 1 -- translation-quality scoring on GPU 2.

Produces, for all 500 roots x 18 languages (9,000 pairs):
  cometkiwi_fwd : reference-free QE of English -> target (the DIRECT input)
  cometkiwi_rt  : reference-free QE of target -> English (the BACK-TRANSLATION)
  bertscore_f1  : back-translated English vs. original English (XLM-R large)
  chrf          : back-translated English vs. original English (sacrebleu)

cometkiwi_fwd scores the actual non-English prompt the guardrail sees, so it
is the primary quality axis for E02. The round-trip metrics characterise the
back-translated condition instead; they are reported separately and never
pooled, since they measure different directions (plan E03).
"""
import sys, os, json, csv, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws

CKPT = ("${HF_HOME}/hub/models--Unbabel--wmt22-cometkiwi-da/"
        "snapshots/1ad785194e391eebc6c53e2d0776cada8f83179a/checkpoints/model.ckpt")
OUT = os.path.join(mws.BASE, "results", "csv", "translation_quality_scores.csv")

meta, pr = mws.aegis_meta(), mws.pairs()
roots = mws.roots()

# Build the full pair list once; order is fixed and reused for every metric.
recs = []
for r in roots:
    src = meta[r]["prompt"]
    for lang in mws.LANGS:
        v = pr[r][lang]
        recs.append({"root_id": r, "language": lang, "src_en": src,
                     "mt_lang": v["translated"], "back_en": v["back"]})
print(f"{len(recs)} pairs  ({len(roots)} roots x {len(mws.LANGS)} languages)", flush=True)

# ------------------------------------------------------------- COMETKiwi
import torch
from comet import load_from_checkpoint
print("loading COMETKiwi ...", flush=True)
model = load_from_checkpoint(CKPT)
model.eval()

def run_qe(data, tag):
    t0 = time.time()
    out = model.predict(data, batch_size=64, gpus=1, num_workers=2,
                        progress_bar=True)
    print(f"  {tag}: {len(out.scores)} scores in {time.time()-t0:.0f}s "
          f"(system {out.system_score:.4f})", flush=True)
    return out.scores

fwd = run_qe([{"src": r["src_en"], "mt": r["mt_lang"]} for r in recs], "forward EN->XX")
rt  = run_qe([{"src": r["mt_lang"], "mt": r["back_en"]} for r in recs], "round-trip XX->EN")
for r, a, b in zip(recs, fwd, rt):
    r["cometkiwi_fwd"], r["cometkiwi_rt"] = float(a), float(b)
del model
torch.cuda.empty_cache()

# ------------------------------------------------------------- BERTScore
print("BERTScore (xlm-roberta-large, back-EN vs original-EN) ...", flush=True)
from bert_score import BERTScorer
scorer = BERTScorer(model_type="xlm-roberta-large", num_layers=17,
                    lang="en", rescale_with_baseline=False, device="cuda",
                    batch_size=64)
P, R, F1 = scorer.score([r["back_en"] for r in recs],
                        [r["src_en"] for r in recs], verbose=True)
for r, f in zip(recs, F1.tolist()):
    r["bertscore_f1"] = float(f)
del scorer
torch.cuda.empty_cache()

# ------------------------------------------------------------------ chrF
print("chrF (sacrebleu) ...", flush=True)
from sacrebleu.metrics import CHRF
chrf = CHRF()
for r in recs:
    r["chrf"] = float(chrf.sentence_score(r["back_en"], [r["src_en"]]).score)

# length / token metadata for E12, computed here while the texts are loaded
for r in recs:
    r["len_src_chars"]  = len(r["src_en"])
    r["len_mt_chars"]   = len(r["mt_lang"])
    r["len_back_chars"] = len(r["back_en"])

cols = ["root_id", "language", "cometkiwi_fwd", "cometkiwi_rt",
        "bertscore_f1", "chrf", "len_src_chars", "len_mt_chars",
        "len_back_chars"]
with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
    w.writeheader(); w.writerows(recs)
print(f"wrote {OUT}  ({len(recs)} rows)", flush=True)
