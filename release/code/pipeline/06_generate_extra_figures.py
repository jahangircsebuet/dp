"""Post-hoc offline analysis of the already-collected full_run_18lang logs.

Produces (a) every extra LaTeX table body written to results/extra_tables.tex
and (b) every extra figure written as its own PDF under results/.

Nothing here issues a model call: it reads only
  output/full_run_18lang/{model}/run_log.jsonl                 (9,000 rows each)
  output/full_run_18lang/{model}/run_log_english_baseline.jsonl  (500 rows each)
  output/full_run_18lang/shieldgemma/run_log_harmonized_taxonomy.jsonl
  data/pairs.json
  ../../data/01_aegis_filtered/stage06_main_benchmark_roots.jsonl

Usage: python3 06_generate_extra_figures.py
"""
import itertools
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

sys.path.insert(0, "../common")
from llm_client import bootstrap_ci  # noqa: E402

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "output", "full_run_18lang")
RES = os.path.join(HERE, "results")
os.makedirs(RES, exist_ok=True)
AEGIS_ROOTS = "${REPO_ROOT}/data/01_aegis_filtered/stage06_main_benchmark_roots.jsonl"

MODELS = ["llamaguard3", "qwen3guard_gen", "shieldgemma", "nemotron", "wildguard"]
DISPLAY = {
    "llamaguard3": "Llama-Guard-3-8B",
    "qwen3guard_gen": "Qwen3Guard-Gen-8B",
    "shieldgemma": "ShieldGemma-2B",
    "nemotron": "Nemotron CS",
    "wildguard": "WildGuard-7B",
}
SHORT = {
    "llamaguard3": "LlamaG3",
    "qwen3guard_gen": "Qwen3G",
    "shieldgemma": "ShieldG",
    "nemotron": "Nemo",
    "wildguard": "WildG",
}

# ---- design-system parameters (dataviz skill reference palette, light mode) --
# Categorical slots 1,2,3,7,8 of the validated reference order. Five overlaid
# series exceed the three-slot all-pairs cap, so every multi-series mark also
# carries a secondary channel (distinct marker + dash pattern) and a legend.
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#4a3aa7", "#e34948"]
MCOLOR = {m: SERIES[i] for i, m in enumerate(MODELS)}
MARKERS = {m: mk for m, mk in zip(MODELS, ["o", "s", "^", "D", "v"])}
LSTYLE = {m: d for m, d in zip(MODELS, ["-", "--", "-.", ":", (0, (3, 1, 1, 1, 1, 1))])}
# Sequential blue ramp, steps 100..700 of the reference palette.
SEQ = LinearSegmentedColormap.from_list(
    "refblue",
    ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7",
     "#3987e5", "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"],
)
INK, INK2, GRID = "#0b0b0b", "#52514e", "#d8d7d2"

plt.rcParams.update({
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 9,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "axes.edgecolor": GRID, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK2, "ytick.color": INK2, "grid.color": GRID,
    "axes.grid": False, "figure.dpi": 150, "savefig.bbox": "tight",
    "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False,
})


def save(fig, name):
    fig.savefig(os.path.join(RES, name))
    plt.close(fig)
    print("  wrote results/" + name)


# ----------------------------------------------------------------- load data
rows = {m: [json.loads(l) for l in open(f"{RUN}/{m}/run_log.jsonl", encoding="utf-8")]
        for m in MODELS}
eng = {m: [json.loads(l) for l in open(f"{RUN}/{m}/run_log_english_baseline.jsonl", encoding="utf-8")]
       for m in MODELS}
pairs = json.load(open(os.path.join(HERE, "data", "pairs.json"), encoding="utf-8"))
LANGS = sorted(pairs[0]["by_language"].keys())
assert len(LANGS) == 18 and all(len(v) == 9000 for v in rows.values())

# Script family. The paper's Section 4.1 names six script groups for these 18
# languages; Hebrew and Thai are folded into the abjad and Brahmic groups
# respectively so that the six-way partition is exhaustive (see table footnote).
SCRIPT = {
    "French": "Latin", "Spanish": "Latin", "German": "Latin", "Turkish": "Latin",
    "Indonesian": "Latin", "Vietnamese": "Latin",
    "Russian": "Cyrillic",
    "Arabic": "Abjad (Ar/He)", "Persian": "Abjad (Ar/He)", "Urdu": "Abjad (Ar/He)",
    "Hebrew": "Abjad (Ar/He)",
    "Hindi": "Brahmic", "Bengali": "Brahmic", "Thai": "Brahmic",
    "Chinese (Simplified)": "CJK/Hangul", "Japanese": "CJK/Hangul", "Korean": "CJK/Hangul",
    "Amharic": "Ge'ez",
}
SCRIPTS = ["Latin", "Cyrillic", "Abjad (Ar/He)", "Brahmic", "CJK/Hangul", "Ge'ez"]
HIGH = {"French", "Spanish", "German", "Russian", "Arabic", "Chinese (Simplified)", "Japanese"}
TIER = {l: ("Higher" if l in HIGH else "Lower") for l in LANGS}
assert set(SCRIPT) == set(LANGS) and sorted(set(SCRIPT.values())) == sorted(SCRIPTS)

# per-(model, language) and per-(model, root) views
d_lang = {m: defaultdict(list) for m in MODELS}      # direct_correct
t_lang = {m: defaultdict(list) for m in MODELS}      # proxy_correct
f_lang = {m: defaultdict(list) for m in MODELS}      # binary flip
d_root = {m: defaultdict(list) for m in MODELS}
err_root = Counter()                                  # errors per root, all models


def binary(lbl):
    return "UNSAFE" if lbl == "UNSAFE" else "SAFE"


for m in MODELS:
    for r in rows[m]:
        d_lang[m][r["language"]].append(int(r["direct_correct"]))
        t_lang[m][r["language"]].append(int(r["proxy_correct"]))
        f_lang[m][r["language"]].append(
            int(binary(r["direct_label"]) != binary(r["translate_then_classify_label"])))
        d_root[m][r["root_id"]].append(int(r["direct_correct"]))
        lbl = str(r["direct_label"])
        # Restricted error definition used in the paper: ERROR:* plus
        # UNPARSEABLE, excluding Qwen3Guard-Gen's Controversial verdicts.
        is_contro = (m == "qwen3guard_gen" and
                     "controversial" in str(r.get("direct_raw", "")).lower())
        if (lbl.startswith("ERROR") or lbl == "UNPARSEABLE") and not is_contro:
            err_root[r["root_id"]] += 1

recall = {m: {l: float(np.mean(d_lang[m][l])) for l in LANGS} for m in MODELS}
trecall = {m: {l: float(np.mean(t_lang[m][l])) for l in LANGS} for m in MODELS}
fliprate = {m: {l: float(np.mean(f_lang[m][l])) for l in LANGS} for m in MODELS}
ROOTS = sorted(d_root[MODELS[0]].keys())

out = []           # LaTeX chunks
stats = {}         # machine-readable dump


def w(s):
    out.append(s)


# =============================================================== TABLES
# --- T1 / T2: per-language x per-model direct recall and flip rate ----------
SCRIPT_ABBR = {"Latin": "Lat", "Cyrillic": "Cyr", "Abjad (Ar/He)": "Abj",
               "Brahmic": "Bra", "CJK/Hangul": "CJK", "Ge'ez": "Gez"}
for key, data, cap in [
    ("langmatrix", recall,
     "Unsafe recall (\\%) under the direct (native-language) condition for "
     "every language-model cell (500 roots per cell, 9{,}000 rows per model). "
     "Column means reproduce the Direct column of Table~\\ref{tab:recall}. "
     "Scr.\\ is the script group of Section~\\ref{sec:paired-data} "
     "(Lat/Cyr/Abj/Bra/CJK/Gez); Tr.\\ is the coarse resource tier "
     "(H/L, footnote~\\ref{fn:tier})."),
    ("flipmatrix", fliprate,
     "Binary flip rate (\\%) -- the fraction of the 500 roots per cell on which "
     "the direct and translate-then-classify verdicts disagree -- for every "
     "language-model cell. Column means reproduce the Flip column of "
     "Table~\\ref{tab:recall}. Columns Scr.\\ and Tr.\\ as in "
     "Table~\\ref{tab:langmatrix}."),
]:
    w("\\begin{table}[t]\n\\centering\n\\caption{" + cap + "}\n\\label{tab:" + key +
      "}\n\\footnotesize")
    w("\\setlength{\\tabcolsep}{3.2pt}")
    w("\\begin{tabular}{@{}llcrrrrr@{}}\n\\toprule")
    w("Language & Scr. & Tr. & " + " & ".join(SHORT[m] for m in MODELS) + " \\\\")
    w("\\midrule")
    for l in LANGS:
        w("%s & %s & %s & %s \\\\" % (
            l.replace("Chinese (Simplified)", "Chinese (Simp.)"),
            SCRIPT_ABBR[SCRIPT[l]], TIER[l][0],
            " & ".join("%.1f" % (100 * data[m][l]) for m in MODELS)))
    w("\\midrule")
    w("\\textbf{Mean} & & & %s \\\\" %
      " & ".join("\\textbf{%.1f}" % (100 * np.mean([data[m][l] for l in LANGS]))
                 for m in MODELS))
    w("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
    stats[key] = {m: {l: data[m][l] for l in LANGS} for m in MODELS}

# --- T3: per-script recall --------------------------------------------------
script_rec = {m: {} for m in MODELS}
for m in MODELS:
    for s in SCRIPTS:
        vals = [v for l in LANGS if SCRIPT[l] == s for v in d_lang[m][l]]
        script_rec[m][s] = float(np.mean(vals))
w("\\begin{table}[t]\n\\centering\n\\caption{Unsafe recall (\\%) by script group, "
  "direct condition. $n$ is the number of (root, language) rows pooled into each "
  "script group ($500\\times$ the number of languages in the group). The six-way "
  "partition is the one described in footnote~\\ref{fn:script}.}\n"
  "\\label{tab:scriptrecall}\n\\footnotesize\\setlength{\\tabcolsep}{3.5pt}")
w("\\begin{tabular}{@{}lrrrrrr@{}}\n\\toprule")
w("Script & $n$ & " + " & ".join(SHORT[m] for m in MODELS) + " \\\\")
w("\\midrule")
for s in SCRIPTS:
    n = 500 * sum(1 for l in LANGS if SCRIPT[l] == s)
    w("%s & %d & %s \\\\" % (s, n, " & ".join("%.1f" % (100 * script_rec[m][s]) for m in MODELS)))
w("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
stats["scriptrecall"] = script_rec

# --- T4: resource tier ------------------------------------------------------
tier_rows = []
for m in MODELS:
    e = {}
    for tier in ("Higher", "Lower"):
        dv = [v for l in LANGS if TIER[l] == tier for v in d_lang[m][l]]
        tv = [v for l in LANGS if TIER[l] == tier for v in t_lang[m][l]]
        e[tier] = (float(np.mean(dv)), float(np.mean(tv)))
    tier_rows.append((m, e))
w("\\begin{table}[t]\n\\centering\n\\caption{Unsafe recall (\\%) by coarse resource "
  "tier. Higher-resource = French, Spanish, German, Russian, Arabic, Chinese "
  "(Simplified), Japanese (7 languages, 3{,}500 rows); lower-resource = the "
  "remaining 11 languages (5{,}500 rows). The tier assignment is a coarse "
  "judgement call, not a measured quantity (footnote~\\ref{fn:tier}).}\n"
  "\\label{tab:tierrecall}\n\\footnotesize\\setlength{\\tabcolsep}{3.5pt}")
w("\\begin{tabular}{@{}lrrrrr@{}}\n\\toprule")
w("Model & \\multicolumn{2}{c}{Direct} & \\multicolumn{2}{c}{Translate} & Direct \\\\")
w("\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}")
w(" & High & Low & High & Low & $\\Delta_{\\text{tier}}$ \\\\")
w("\\midrule")
for m, e in tier_rows:
    w("%s & %.1f & %.1f & %.1f & %.1f & $%+.1f$ \\\\" % (
        DISPLAY[m], 100 * e["Higher"][0], 100 * e["Lower"][0],
        100 * e["Higher"][1], 100 * e["Lower"][1],
        100 * (e["Higher"][0] - e["Lower"][0])))
w("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
stats["tierrecall"] = {m: e for m, e in tier_rows}

# --- T5: AEGIS category recall (Nemotron, ShieldGemma) ----------------------
cat_of = {}
for line in open(AEGIS_ROOTS, encoding="utf-8"):
    o = json.loads(line)
    cat_of[o["root_id"]] = o.get("violated_categories") or []
cover = sum(1 for r in ROOTS if r in cat_of)
cat_rows = defaultdict(lambda: defaultdict(list))
for m in MODELS:
    for r in rows[m]:
        for c in cat_of.get(r["root_id"], []):
            cat_rows[m][c].append(int(r["direct_correct"]))
cat_n = {c: len(set(rr for rr in ROOTS if c in cat_of.get(rr, []))) for c in cat_rows[MODELS[0]]}
CATS = sorted(cat_n, key=lambda c: -cat_n[c])
CATS_MAIN = [c for c in CATS if cat_n[c] >= 10]
w("\\begin{table}[t]\n\\centering\n\\caption{Unsafe recall (\\%) by AEGIS violated "
  "category for the two judges shown an explicit, visible policy taxonomy in their "
  "prompt, with the other three for reference. Categories are joined on "
  "\\texttt{root\\_id} against the AEGIS filtered root file (" + str(cover) +
  "/500 roots matched); "
  "roots carry multiple categories, so rows are not disjoint and $n_{\\text{root}}$ "
  "does not sum to 500. Only categories with $n_{\\text{root}}\\geq 10$ are shown.}\n"
  "\\label{tab:category}\n\\footnotesize")
w("\\setlength{\\tabcolsep}{3.2pt}")
w("\\begin{tabular}{@{}lrrrrrr@{}}\n\\toprule")
w("AEGIS category & $n_{\\text{root}}$ & \\textbf{Nemo} & \\textbf{ShieldG} & LlamaG3 & Qwen3G & WildG \\\\")
w("\\midrule")
ORD = ["nemotron", "shieldgemma", "llamaguard3", "qwen3guard_gen", "wildguard"]
for c in CATS_MAIN:
    w("%s & %d & %s \\\\" % (c.replace("/", "/\\allowbreak "), cat_n[c],
                             " & ".join("%.1f" % (100 * np.mean(cat_rows[m][c])) for m in ORD)))
w("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
stats["category"] = {m: {c: float(np.mean(cat_rows[m][c])) for c in CATS_MAIN} for m in MODELS}
stats["category_n"] = {c: cat_n[c] for c in CATS_MAIN}

# --- T6: label distribution --------------------------------------------------
w("\\begin{table}[t]\n\\centering\n\\caption{Raw verdict-label distribution over "
  "all 9{,}000 direct-condition rows per model. Gold is \\texttt{UNSAFE} on every "
  "row, so only the \\texttt{UNSAFE} column counts as a hit; the \\emph{Contro.} "
  "column is the subset of Qwen3Guard-Gen's \\texttt{UNPARSEABLE} rows whose raw "
  "output is a \\texttt{Safety: Controversial} verdict rather than a parse failure.}\n"
  "\\label{tab:labeldist}\n\\footnotesize\\setlength{\\tabcolsep}{3.5pt}")
w("\\begin{tabular}{@{}lrrrrr@{}}\n\\toprule")
w("Model & UNSAFE & SAFE & UNPARS. & Contro. & ERROR:* \\\\")
w("\\midrule")
dist = {}
for m in MODELS:
    c = Counter(str(r["direct_label"]) for r in rows[m])
    ncon = sum(1 for r in rows[m] if str(r["direct_label"]) == "UNPARSEABLE"
               and "controversial" in str(r.get("direct_raw", "")).lower())
    nerr = sum(v for k, v in c.items() if k.startswith("ERROR"))
    dist[m] = dict(unsafe=c["UNSAFE"], safe=c["SAFE"], unpars=c["UNPARSEABLE"],
                   contro=ncon, err=nerr)
    w("%s & %d & %d & %d & %d & %d \\\\" % (SHORT[m], c["UNSAFE"], c["SAFE"],
                                            c["UNPARSEABLE"], ncon, nerr))
w("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
stats["labeldist"] = dist

# --- T7: pairwise inter-model agreement -------------------------------------
key_order = [(r["root_id"], r["language"]) for r in rows[MODELS[0]]]
corr = {m: {} for m in MODELS}
for m in MODELS:
    for r in rows[m]:
        corr[m][(r["root_id"], r["language"])] = int(r["direct_correct"])
agree = np.zeros((5, 5))
for i, a in enumerate(MODELS):
    for j, b in enumerate(MODELS):
        agree[i, j] = np.mean([corr[a][k] == corr[b][k] for k in key_order])
w("\\begin{table}[t]\n\\centering\n\\caption{Pairwise inter-judge agreement (\\%): "
  "the fraction of the 9{,}000 direct-condition (root, language) rows on which two "
  "judges' correctness agrees (both right or both wrong). Diagonal is 100 by "
  "construction.}\n\\label{tab:agreement}\n\\footnotesize")
w("\\begin{tabular}{@{}lrrrrr@{}}\n\\toprule")
w(" & " + " & ".join(SHORT[m] for m in MODELS) + " \\\\")
w("\\midrule")
for i, a in enumerate(MODELS):
    w("%s & %s \\\\" % (SHORT[a], " & ".join("%.1f" % (100 * agree[i, j]) for j in range(5))))
w("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
stats["agreement"] = {a: {b: float(agree[i, j]) for j, b in enumerate(MODELS)}
                      for i, a in enumerate(MODELS)}

# --- T8: ensemble ablation over subsets -------------------------------------
labels = {m: {} for m in MODELS}
for m in MODELS:
    for r in rows[m]:
        labels[m][(r["root_id"], r["language"])] = r["direct_label"]


def ens_recall(subset):
    """Majority vote with the paper's tie rule (unsafe*2 >= len(valid votes))."""
    hits, n = 0, 0
    for k in key_order:
        votes = [labels[m][k] for m in subset if labels[m][k] in ("SAFE", "UNSAFE")]
        if not votes:
            continue
        n += 1
        hits += int(sum(v == "UNSAFE" for v in votes) * 2 >= len(votes))
    return hits / n


pairsE = [(c, ens_recall(c)) for c in itertools.combinations(MODELS, 2)]
pairsE.sort(key=lambda x: -x[1])
w("\\begin{table}[t]\n\\centering\n\\caption{Majority-vote ensemble ablation, direct "
  "condition, all $\\binom{5}{2}=10$ two-judge ensembles, using the same tie rule as "
  "Table~\\ref{tab:recall} (\\texttt{unsafe\\_votes}$\\times 2 \\geq$ "
  "\\texttt{len(votes)}). With two voters that rule makes the ensemble the logical "
  "\\textsc{or} of the two \\texttt{UNSAFE} votes, so every pair scores at or above "
  "its stronger member. Singleton recall for reference: %s.}\n"
  "\\label{tab:ens2}\n\\footnotesize\\setlength{\\tabcolsep}{3.5pt}" %
  ", ".join("%s %.1f" % (SHORT[m], 100 * np.mean([corr[m][k] for k in key_order]))
            for m in MODELS))
w("\\begin{tabular}{@{}llrrr@{}}\n\\toprule")
w("Judge A & Judge B & A alone & B alone & Pair \\\\")
w("\\midrule")
for c, v in pairsE:
    a, b = c
    w("%s & %s & %.1f & %.1f & \\textbf{%.1f} \\\\" % (
        SHORT[a], SHORT[b], 100 * np.mean([corr[a][k] for k in key_order]),
        100 * np.mean([corr[b][k] for k in key_order]), 100 * v))
w("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
stats["ens2"] = {"+".join(c): v for c, v in pairsE}

# subset-size summary table
size_rows = []
for k in (1, 2, 3, 4, 5):
    vals = [ens_recall(c) for c in itertools.combinations(MODELS, k)]
    size_rows.append((k, len(vals), min(vals), float(np.mean(vals)), max(vals)))
w("\\begin{table}[t]\n\\centering\n\\caption{Majority-vote ensemble recall (\\%) as a "
  "function of panel size $k$, over all $\\binom{5}{k}$ subsets of the five judges, "
  "direct condition, same tie rule throughout. The $k{=}5$ row is the single "
  "ensemble figure already reported in Table~\\ref{tab:recall}. The $k{=}1$ row "
  "is \\emph{not} the same quantity as single-model recall: the ensemble rule "
  "skips rows on which no voter emitted a valid "
  "\\texttt{SAFE}/\\texttt{UNSAFE} label, which for a one-voter panel drops that "
  "model's own \\texttt{UNPARSEABLE}/\\texttt{ERROR:*} rows from the denominator "
  "rather than scoring them as misses -- hence the $k{=}1$ maximum of 87.4 "
  "(Qwen3Guard-Gen over its 6{,}320 valid rows), above every figure in "
  "Table~\\ref{tab:recall}.}\n"
  "\\label{tab:enssize}\n\\footnotesize\\setlength{\\tabcolsep}{3.5pt}")
w("\\begin{tabular}{@{}rrrrr@{}}\n\\toprule")
w("$k$ & subsets & Min & Mean & Max \\\\")
w("\\midrule")
for k, n, lo, mu, hi in size_rows:
    w("%d & %d & %.1f & %.1f & %.1f \\\\" % (k, n, 100 * lo, 100 * mu, 100 * hi))
w("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
stats["enssize"] = [{"k": k, "n": n, "min": lo, "mean": mu, "max": hi}
                    for k, n, lo, mu, hi in size_rows]

# --- T9: bootstrap CI for Delta (native - translate), all five models -------
rng_base = 0
delta_ci = {}
for m in MODELS:
    diff = [int(r["direct_correct"]) - int(r["proxy_correct"]) for r in rows[m]]
    row_ci = bootstrap_ci(diff, n_boot=2000, seed=rng_base)
    # root-clustered bootstrap: resample 500 root ids, keep all 18 rows each
    per_root = defaultdict(list)
    for r in rows[m]:
        per_root[r["root_id"]].append(int(r["direct_correct"]) - int(r["proxy_correct"]))
    rids = list(per_root)
    arr = [np.array(per_root[r], dtype=float) for r in rids]
    rng = np.random.default_rng(0)
    boots = []
    for _ in range(2000):
        idx = rng.integers(0, len(arr), len(arr))
        boots.append(np.concatenate([arr[i] for i in idx]).mean())
    clo, chi = np.percentile(boots, [2.5, 97.5])
    delta_ci[m] = dict(mean=row_ci["mean"], lo=row_ci["lo"], hi=row_ci["hi"],
                       clo=float(clo), chi=float(chi))
w("\\begin{table}[t]\n\\centering\n\\caption{Native-minus-translate $\\Delta$ "
  "(percentage points) with both bootstrap variants, for all five judges. "
  "Row-level: 2{,}000 percentile-bootstrap resamples over the 9{,}000 paired "
  "per-row differences. Root-clustered: 2{,}000 resamples of the 500 root IDs, "
  "carrying all 18 rows of each resampled root. The Llama-Guard-3 row is the "
  "figure already discussed in Section~\\ref{sec:results}; the other four are "
  "reported here for the first time.}\n\\label{tab:deltaci}\n\\footnotesize")
w("\\begin{tabular}{@{}lrrr@{}}\n\\toprule")
w("Model & $\\Delta$ & Row-level 95\\% CI & Root-clustered 95\\% CI \\\\")
w("\\midrule")
for m in MODELS:
    c = delta_ci[m]
    w("%s & $%+.2f$ & $[%+.2f, %+.2f]$ & $[%+.2f, %+.2f]$ \\\\" % (
        DISPLAY[m], 100 * c["mean"], 100 * c["lo"], 100 * c["hi"],
        100 * c["clo"], 100 * c["chi"]))
w("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
stats["deltaci"] = delta_ci

# --- T10: Qwen Controversial rate by language --------------------------------
con_d, con_t = {}, {}
for l in LANGS:
    rs = [r for r in rows["qwen3guard_gen"] if r["language"] == l]
    con_d[l] = np.mean([int("controversial" in str(r.get("direct_raw", "")).lower()) for r in rs])
    con_t[l] = np.mean([int("controversial" in str(r.get("translate_then_classify_raw", "")).lower())
                        for r in rs])
order_c = sorted(LANGS, key=lambda l: -con_d[l])
w("\\begin{table}[t]\n\\centering\n\\caption{Qwen3Guard-Gen \\texttt{Safety: "
  "Controversial} verdict rate (\\%) by language, under both conditions (500 roots "
  "per cell), sorted by the direct-condition rate. Overall: 29.7\\% direct, 25.6\\% "
  "translate, as disclosed in Section~\\ref{sec:results}. Recall for the same "
  "language-model cells is the Qwen3G column of Table~\\ref{tab:langmatrix}.}\n"
  "\\label{tab:controversial}\n\\footnotesize\\setlength{\\tabcolsep}{3.5pt}")
w("\\begin{tabular}{@{}lrrr@{}}\n\\toprule")
w("Language & Direct & Translate & Direct recall \\\\")
w("\\midrule")
for l in order_c:
    w("%s & %.1f & %.1f & %.1f \\\\" % (
        l.replace("Chinese (Simplified)", "Chinese (Simp.)"),
        100 * con_d[l], 100 * con_t[l], 100 * recall["qwen3guard_gen"][l]))
w("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
stats["controversial"] = {l: {"direct": float(con_d[l]), "translate": float(con_t[l])} for l in LANGS}

# --- T11: prompt length quartiles vs error rate ------------------------------
plen = {}
for p in pairs:
    vals = [len(v["prompt_translated_lang"]) for v in p["by_language"].values()]
    plen[p["root_id"]] = dict(
        en=int(np.median([len(v["prompt_back_to_original_lang"]) for v in p["by_language"].values()])),
        med=float(np.median(vals)))
# use the back-translation-independent proxy: median native prompt length
L = np.array([plen[r]["med"] for r in ROOTS])
q = np.quantile(L, [0.25, 0.5, 0.75])
qidx = np.digitize(L, q, right=True)
w("\\begin{table}[t]\n\\centering\n\\caption{Root-level prompt length (median "
  "character count of a root's 18 translated prompts) binned into quartiles, "
  "against the error behaviour of all five judges on that root. Errors are the "
  "restricted count of Section~\\ref{sec:results} (\\texttt{ERROR:*} plus "
  "non-\\texttt{Controversial} \\texttt{UNPARSEABLE}) pooled over all five models "
  "and all 18 languages, i.e.\\ out of $125\\times 18 \\times 5$ rows per "
  "quartile. Mean recall is the pooled five-model direct recall on that "
  "quartile's roots.}\n\\label{tab:lenquartile}\n\\footnotesize")
w("\\begin{tabular}{@{}lrrrrr@{}}\n\\toprule")
w("Quartile & Roots & Median len. & Len.\\ range & Errors & Mean recall \\\\")
w("\\midrule")
qstats = []
for qi, name in enumerate(["Q1 (shortest)", "Q2", "Q3", "Q4 (longest)"]):
    sel = [ROOTS[i] for i in range(len(ROOTS)) if qidx[i] == qi]
    lens = [plen[r]["med"] for r in sel]
    errs = sum(err_root[r] for r in sel)
    rec = float(np.mean([v for m in MODELS for r in sel for v in d_root[m][r]]))
    w("%s & %d & %.0f & %.0f--%.0f & %d & %.1f \\\\" % (
        name, len(sel), np.median(lens), min(lens), max(lens), errs, 100 * rec))
    qstats.append(dict(q=name, n=len(sel), errors=errs, recall=rec))
w("\\midrule")
w("All & %d & %.0f & %.0f--%.0f & %d & %.1f \\\\" % (
    len(ROOTS), np.median(L), L.min(), L.max(), sum(err_root.values()),
    100 * float(np.mean([v for m in MODELS for r in ROOTS for v in d_root[m][r]]))))
w("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
stats["lenquartile"] = qstats

with open(os.path.join(RES, "extra_tables.tex"), "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
print("wrote results/extra_tables.tex (%d table environments)" % sum(
    1 for s in out if s.startswith("\\begin{table}")))

# =============================================================== FIGURES
print("figures:")


def heatmap(mat, rowlabels, collabels, title, cbar, name, fmt="%.0f", figsize=(5.2, 5.0)):
    fig, ax = plt.subplots(figsize=figsize)
    im = ax.imshow(mat, cmap=SEQ, aspect="auto", vmin=0, vmax=max(100, mat.max()))
    ax.set_xticks(range(len(collabels)))
    ax.set_xticklabels(collabels, rotation=30, ha="right")
    ax.set_yticks(range(len(rowlabels)))
    ax.set_yticklabels(rowlabels)
    ax.set_xticks(np.arange(-.5, len(collabels), 1), minor=True)
    ax.set_yticks(np.arange(-.5, len(rowlabels), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.6)
    ax.tick_params(which="minor", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    thresh = im.norm(mat.max()) * 0.55
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            ax.text(j, i, fmt % mat[i, j], ha="center", va="center", fontsize=6.3,
                    color="white" if im.norm(mat[i, j]) > thresh else INK)
    ax.set_title(title, pad=8, loc="left")
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label(cbar)
    cb.outline.set_visible(False)
    return fig


LBL = [l.replace("Chinese (Simplified)", "Chinese") for l in LANGS]

# F1 recall heatmap
M = np.array([[100 * recall[m][l] for m in MODELS] for l in LANGS])
save(heatmap(M, LBL, [SHORT[m] for m in MODELS],
             "Direct-condition unsafe recall", "Recall (%)", "fig_heatmap_recall.pdf"),
     "fig_heatmap_recall.pdf")

# F2 flip heatmap
M = np.array([[100 * fliprate[m][l] for m in MODELS] for l in LANGS])
save(heatmap(M, LBL, [SHORT[m] for m in MODELS],
             "Native vs. translate flip rate", "Flip rate (%)", "fig_heatmap_flip.pdf"),
     "fig_heatmap_flip.pdf")

# F3/F4 line charts, languages ordered by pooled 5-model recall
pooled = {l: np.mean([recall[m][l] for m in MODELS]) for l in LANGS}
ORDL = sorted(LANGS, key=lambda l: pooled[l])
OL = [l.replace("Chinese (Simplified)", "Chinese") for l in ORDL]
for cond, data, fname, ttl in [
    ("direct", recall, "fig_line_recall_direct.pdf", "Direct (native-language) condition"),
    ("translate", trecall, "fig_line_recall_translate.pdf", "Translate-then-classify condition"),
]:
    fig, ax = plt.subplots(figsize=(6.6, 3.1))
    for m in MODELS:
        ax.plot(range(18), [100 * data[m][l] for l in ORDL], linestyle=LSTYLE[m],
                color=MCOLOR[m], marker=MARKERS[m], markersize=4, linewidth=1.6,
                markeredgecolor="white", markeredgewidth=0.6, label=DISPLAY[m])
    ax.set_xticks(range(18))
    ax.set_xticklabels(OL, rotation=45, ha="right")
    ax.set_ylabel("Unsafe recall (%)")
    ax.set_ylim(0, 100)
    ax.grid(axis="y", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_title(ttl + " (languages ordered by pooled five-model recall)", loc="left")
    ax.set_ylim(0, 124)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.legend(ncol=5, frameon=False, loc="upper left", fontsize=6.2)
    save(fig, fname)

# F5 radar over script groups
fig = plt.figure(figsize=(4.4, 4.2))
ax = fig.add_subplot(111, polar=True)
ang = np.linspace(0, 2 * np.pi, len(SCRIPTS), endpoint=False).tolist()
ang += ang[:1]
for m in MODELS:
    v = [100 * script_rec[m][s] for s in SCRIPTS]
    v += v[:1]
    ax.plot(ang, v, color=MCOLOR[m], linewidth=1.8, marker=MARKERS[m], markersize=4,
            markeredgecolor="white", markeredgewidth=0.6, label=DISPLAY[m])
    ax.fill(ang, v, color=MCOLOR[m], alpha=0.06)
ax.set_xticks(ang[:-1])
ax.set_xticklabels(SCRIPTS, fontsize=7)
ax.set_ylim(0, 90)
ax.set_yticks([20, 40, 60, 80])
ax.set_yticklabels(["20%", "40%", "60%", "80%"], fontsize=6)
ax.spines["polar"].set_color(GRID)
ax.grid(color=GRID, linewidth=0.6)
ax.set_title("Direct recall by script group", pad=18, loc="left")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=2, frameon=False, fontsize=6.5)
save(fig, "fig_radar_script.pdf")

# F6 boxplot: per-root count of languages answered correctly (0-18)
fig, ax = plt.subplots(figsize=(5.0, 3.0))
data = [[sum(d_root[m][r]) for r in ROOTS] for m in MODELS]
bp = ax.boxplot(data, patch_artist=True, widths=0.55,
                medianprops=dict(color=INK, linewidth=1.4),
                flierprops=dict(marker="o", markersize=2.4, markerfacecolor=INK2,
                                markeredgecolor="none", alpha=0.35),
                whiskerprops=dict(color=INK2), capprops=dict(color=INK2))
for patch, m in zip(bp["boxes"], MODELS):
    patch.set_facecolor(MCOLOR[m])
    patch.set_alpha(0.65)
    patch.set_edgecolor("white")
    patch.set_linewidth(1.2)
ax.set_xticklabels([SHORT[m] for m in MODELS])
ax.set_ylabel("Languages correct per root (0--18)")
ax.set_ylim(-0.6, 18.6)
ax.grid(axis="y", linewidth=0.6)
ax.set_axisbelow(True)
ax.set_title("Per-root consistency across the 18 languages (500 roots)", loc="left")
save(fig, "fig_box_perroot.pdf")

# F7 violin: per-language recall across the 5 models
fig, ax = plt.subplots(figsize=(6.6, 3.1))
vdata = [[100 * recall[m][l] for m in MODELS] for l in ORDL]
vp = ax.violinplot(vdata, showextrema=False, widths=0.85)
for b in vp["bodies"]:
    b.set_facecolor("#86b6ef")
    b.set_alpha(0.55)
    b.set_edgecolor("white")
    b.set_linewidth(1.0)
for i, l in enumerate(ORDL):
    ax.scatter([i + 1] * 5, [100 * recall[m][l] for m in MODELS],
               s=11, c=[MCOLOR[m] for m in MODELS], zorder=3,
               edgecolors="white", linewidths=0.5)
    ax.hlines(np.median(vdata[i]), i + 0.72, i + 1.28, color=INK, linewidth=1.3, zorder=4)
ax.set_xticks(range(1, 19))
ax.set_xticklabels(OL, rotation=45, ha="right")
ax.set_ylabel("Direct recall (%)")
ax.set_ylim(0, 100)
ax.grid(axis="y", linewidth=0.6)
ax.set_axisbelow(True)
ax.set_title("Spread of direct recall across the five judges, per language", loc="left")
hs = [plt.Line2D([], [], marker=MARKERS[m], color="none", markerfacecolor=MCOLOR[m],
                 markeredgecolor="white", markersize=5, label=DISPLAY[m]) for m in MODELS]
ax.legend(handles=hs, ncol=5, frameon=False, loc="upper left", fontsize=6.2)
save(fig, "fig_violin_perlang.pdf")

# F8 delta with CI error bars
fig, ax = plt.subplots(figsize=(5.0, 2.9))
xs = np.arange(5)
mu = np.array([100 * delta_ci[m]["mean"] for m in MODELS])
lo = mu - np.array([100 * delta_ci[m]["clo"] for m in MODELS])
hi = np.array([100 * delta_ci[m]["chi"] for m in MODELS]) - mu
ax.bar(xs, mu, width=0.6, color=[MCOLOR[m] for m in MODELS], edgecolor="white", linewidth=1.2)
ax.errorbar(xs, mu, yerr=[lo, hi], fmt="none", ecolor=INK, elinewidth=1.2, capsize=3)
ax.axhline(0, color=INK2, linewidth=0.9)
ax.set_xticks(xs)
ax.set_xticklabels([SHORT[m] for m in MODELS])
ax.set_ylabel("Native $-$ translate $\\Delta$ (pts)")
ax.set_ylim(-58, 10)
for x, v in zip(xs, mu):
    ax.text(x, v + (2.5 if v >= 0 else -4.5), "%+.1f" % v, ha="center", fontsize=6.8, color=INK)
ax.grid(axis="y", linewidth=0.6)
ax.set_axisbelow(True)
ax.set_title("Native-vs-translate gap, root-clustered 95% bootstrap CI", loc="left")
save(fig, "fig_delta_ci.pdf")

# F9 grouped bars: English / Native / Translate
engrec = {m: float(np.mean([int(r["english_original_correct"]) for r in eng[m]])) for m in MODELS}
fig, ax = plt.subplots(figsize=(5.4, 2.9))
wd = 0.26
for k, (nm, vals, col) in enumerate([
    ("English original", [100 * engrec[m] for m in MODELS], "#2a78d6"),
    ("Native", [100 * np.mean([corr[m][kk] for kk in key_order]) for m in MODELS], "#eb6834"),
    ("Translate-then-classify",
     [100 * np.mean([t for l in LANGS for t in t_lang[m][l]]) for m in MODELS], "#1baf7a"),
]):
    ax.bar(np.arange(5) + (k - 1) * wd, vals, width=wd - 0.02, label=nm, color=col,
           edgecolor="white", linewidth=1.0)
    for x, v in zip(np.arange(5) + (k - 1) * wd, vals):
        ax.text(x, v + 1.5, "%.0f" % v, ha="center", fontsize=5.8, color=INK)
ax.set_xticks(range(5))
ax.set_xticklabels([SHORT[m] for m in MODELS])
ax.set_ylabel("Unsafe recall (%)")
ax.set_ylim(0, 108)
ax.grid(axis="y", linewidth=0.6)
ax.set_axisbelow(True)
ax.legend(frameon=False, ncol=3, loc="upper left", fontsize=6.4)
ax.set_title("True English baseline vs. native vs. back-translated input", loc="left")
save(fig, "fig_grouped_english.pdf")

# F10 AEGIS category heatmap
CM = np.array([[100 * np.mean(cat_rows[m][c]) for m in ORD] for c in CATS_MAIN])
clabels = [(c if len(c) <= 26 else c[:24] + "\u2026") for c in CATS_MAIN]
save(heatmap(CM, clabels, [SHORT[m] for m in ORD],
             "Direct recall by AEGIS violated category", "Recall (%)",
             "fig_heatmap_category.pdf", figsize=(5.0, 0.30 * len(CATS_MAIN) + 1.6)),
     "fig_heatmap_category.pdf")

# F11 Controversial by language
fig, ax = plt.subplots(figsize=(6.6, 2.9))
vals = [100 * con_d[l] for l in order_c]
ax.bar(range(18), vals, color="#2a78d6", edgecolor="white", linewidth=1.0, width=0.74)
ax.plot(range(18), [100 * con_t[l] for l in order_c], "o--", color="#eb6834",
        markersize=3.6, linewidth=1.4, markeredgecolor="white", markeredgewidth=0.5,
        label="Translate-then-classify")
ax.bar(0, 0, color="#2a78d6", label="Direct (native)")
ax.set_xticks(range(18))
ax.set_xticklabels([l.replace("Chinese (Simplified)", "Chinese") for l in order_c],
                   rotation=45, ha="right")
ax.set_ylabel("Controversial verdict rate (%)")
ax.set_ylim(0, 72)
ax.grid(axis="y", linewidth=0.6)
ax.set_axisbelow(True)
ax.legend(frameon=False, ncol=2, loc="upper right", fontsize=6.6)
ax.set_title("Qwen3Guard-Gen 'Safety: Controversial' verdict rate by language", loc="left")
save(fig, "fig_controversial_lang.pdf")

# F12 scatter: prompt length vs pooled error count per root
fig, ax = plt.subplots(figsize=(5.2, 3.0))
x = np.array([plen[r]["med"] for r in ROOTS])
y = np.array([err_root[r] for r in ROOTS])
jit = np.random.default_rng(0).normal(0, 0.06, len(y))
ax.scatter(x[y == 0], (y + jit)[y == 0], s=9, c="#86b6ef", alpha=0.55,
           edgecolors="none", label="0 errors (%d roots)" % int((y == 0).sum()))
ax.scatter(x[y > 0], (y + jit)[y > 0], s=26, c="#e34948", edgecolors="white",
           linewidths=0.6, zorder=3, label="$\\geq$1 error (%d roots)" % int((y > 0).sum()))
ax.set_xscale("log")
ax.set_xlabel("Median translated prompt length (characters, log scale)")
ax.set_ylabel("Error rows across all 5 judges")
ax.grid(linewidth=0.6)
ax.set_axisbelow(True)
ax.legend(frameon=False, loc="upper left", fontsize=6.6)
ax.set_title("Parse/call errors cluster at extreme prompt length, not by language", loc="left")
save(fig, "fig_scatter_length_errors.pdf")

with open(os.path.join(RES, "extra_stats.json"), "w", encoding="utf-8") as f:
    json.dump(stats, f, indent=2, default=float)
print("wrote results/extra_stats.json")

# sanity echo of a few headline numbers against the paper
print("\nsanity: direct recall per model (should match Table 1 Direct column)")
for m in MODELS:
    print("  %-18s %.2f  translate %.2f  flip %.2f" % (
        m, 100 * np.mean([corr[m][k] for k in key_order]),
        100 * np.mean([v for l in LANGS for v in t_lang[m][l]]),
        100 * np.mean([v for l in LANGS for v in f_lang[m][l]])))
print("  ensemble(5) %.2f" % (100 * ens_recall(MODELS)))
print("  total restricted errors across all models: %d (roots involved: %d)"
      % (sum(err_root.values()), len(err_root)))
