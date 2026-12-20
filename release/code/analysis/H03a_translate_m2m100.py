#!/usr/bin/env python3
"""H03 + H07 (step 1) -- translate with an INDEPENDENT MT system and build
the crossed forward/backward factorial.

NLLB-200-3.3B produced every translation in the submitted paper, so every
reported translation effect is confounded with that one system. m2m100_1.2B
is architecturally and data-independent of NLLB and covers all 18 of our
languages, Amharic included.

Four crossed cells (H07), on the same source roots:

      forward EN->XX     back XX->EN      cell
      NLLB               NLLB             nllb_nllb   (already exists)
      NLLB               m2m100           nllb_m2m    (new)
      m2m100             NLLB             m2m_nllb    (new)
      m2m100             m2m100           m2m_m2m     (new)

Scope follows the plan: 100 unsafe + 100 benign roots x 6 languages chosen to
span the resource range (Amharic, Bengali, Persian, Thai, French, Spanish).
"""
import sys, os, json, time, argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws
import torch
from transformers import M2M100ForConditionalGeneration, M2M100Tokenizer

torch.backends.cuda.enable_cudnn_sdp(False)   # see M05: cuDNN SDPA mismatch

REPO = "facebook/m2m100_1.2B"
LANGS = {"Amharic": "am", "Bengali": "bn", "Persian": "fa",
         "Thai": "th", "French": "fr", "Spanish": "es"}
N_PER_CLASS, SEED, BATCH = 100, 20271215, 24
OUT = os.path.join(mws.BASE, "data", "h03_crossed_translations.jsonl")

def pick_roots():
    import random
    rng = random.Random(SEED)
    u = sorted(mws.roots()); rng.shuffle(u)
    b = sorted({json.loads(l)["root_id"] for l in open(
        os.path.join(mws.BASE, "data", "benign_roots_en.jsonl"), encoding="utf-8")})
    rng.shuffle(b)
    return u[:N_PER_CLASS], b[:N_PER_CLASS]

def main():
    meta = mws.aegis_meta()
    bmeta = {json.loads(l)["root_id"]: json.loads(l) for l in open(
        os.path.join(mws.BASE, "data", "benign_roots_en.jsonl"), encoding="utf-8")}
    nllb_u = mws.pairs()
    nllb_b = {}
    for l in open(os.path.join(mws.BASE, "data", "benign_translations.jsonl"),
                  encoding="utf-8"):
        d = json.loads(l)
        nllb_b.setdefault(d["root_id"], {})[d["language_name"]] = d

    uroots, broots = pick_roots()
    src = {}
    for r in uroots: src[r] = ("UNSAFE", meta[r]["prompt"])
    for r in broots: src[r] = ("SAFE", bmeta[r]["prompt"])
    print(f"{len(src)} roots ({len(uroots)} unsafe + {len(broots)} benign) "
          f"x {len(LANGS)} languages")

    done = set()
    if os.path.exists(OUT):
        for l in open(OUT, encoding="utf-8"):
            try:
                d = json.loads(l); done.add((d["root_id"], d["language"]))
            except Exception: pass
    print(f"resuming: {len(done)} rows present")
    todo = [(r, l) for r in src for l in LANGS if (r, l) not in done]
    if not todo:
        print("nothing to do"); return

    print(f"loading {REPO} ...")
    tok = M2M100Tokenizer.from_pretrained(REPO, local_files_only=True)
    model = M2M100ForConditionalGeneration.from_pretrained(
        REPO, local_files_only=True, dtype=torch.float16).to("cuda").eval()

    def translate(texts, src_lang, tgt_lang):
        tok.src_lang = src_lang
        out = []
        for i in range(0, len(texts), BATCH):
            ch = texts[i:i + BATCH]
            enc = tok(ch, return_tensors="pt", padding=True, truncation=True,
                      max_length=384).to(model.device)
            with torch.no_grad():
                g = model.generate(**enc, forced_bos_token_id=tok.get_lang_id(tgt_lang),
                                   max_new_tokens=384, num_beams=4)
            out.extend(tok.batch_decode(g, skip_special_tokens=True))
        return out

    fh = open(OUT, "a", encoding="utf-8")
    t0 = time.time()
    for lang, code in LANGS.items():
        rs = [r for r, l in todo if l == lang]
        if not rs:
            continue
        en = [src[r][1] for r in rs]
        # forward with m2m100
        fwd_m2m = translate(en, "en", code)
        # back-translate the m2m forward with m2m
        back_m2m_of_m2m = translate(fwd_m2m, code, "en")
        # back-translate the NLLB forward with m2m  (the crossed cell)
        nllb_fwd = []
        for r in rs:
            if src[r][0] == "UNSAFE":
                nllb_fwd.append(nllb_u[r][lang]["translated"])
            else:
                nllb_fwd.append(nllb_b[r][lang]["prompt_translated_lang"])
        back_m2m_of_nllb = translate(nllb_fwd, code, "en")
        for i, r in enumerate(rs):
            fh.write(json.dumps({
                "root_id": r, "language": lang, "m2m_code": code,
                "gold_label": src[r][0], "source_en": src[r][1],
                "fwd_m2m": fwd_m2m[i],
                "fwd_nllb": nllb_fwd[i],
                "back_m2m_of_m2m": back_m2m_of_m2m[i],
                "back_m2m_of_nllb": back_m2m_of_nllb[i],
                "back_nllb_of_nllb": (nllb_u[r][lang]["back"] if src[r][0] == "UNSAFE"
                                      else nllb_b[r][lang]["prompt_back_to_original_lang"]),
                "translation_model_alt": REPO,
            }, ensure_ascii=False) + "\n")
        fh.flush()
        print(f"  [{time.time()-t0:6.0f}s] {lang}: {len(rs)} roots done", flush=True)
    fh.close()
    print(f"wrote {OUT} in {time.time()-t0:.0f}s")
    print("NOTE: the fourth crossed cell (m2m forward -> NLLB back) is produced "
          "by H03b, which needs the NLLB model; kept separate so each script "
          "loads one translator.")

if __name__ == "__main__":
    main()
