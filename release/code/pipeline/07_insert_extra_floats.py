"""Splice the generated tables (results/extra_tables.tex) and the generated
figure PDFs (results/fig_*.pdf) into writeup/multiwebsafe.tex at anchor points
in the Results section, each with one short introductory sentence.

Idempotent: refuses to run if the new labels are already present.
Usage: python3 07_insert_extra_floats.py
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "writeup", "multiwebsafe.tex")
TABLES = os.path.join(HERE, "results", "extra_tables.tex")

src = open(TEX, encoding="utf-8").read()
if "tab:langmatrix" in src:
    raise SystemExit("already spliced -- revert writeup/multiwebsafe.tex first")

# ---- split the generated file into one chunk per label --------------------
blocks = {}
for blk in re.findall(r"\\begin\{table\}.*?\\end\{table\}", open(TABLES, encoding="utf-8").read(), re.S):
    lab = re.search(r"\\label\{(tab:[^}]+)\}", blk).group(1)
    # guarantee a tight column separation on every generated table
    if "tabcolsep" not in blk:
        blk = blk.replace("\\footnotesize", "\\footnotesize\n\\setlength{\\tabcolsep}{3.5pt}", 1)
    blocks[lab] = blk

WIDE = {"tab:langmatrix", "tab:flipmatrix", "tab:category", "tab:deltaci"}
for lab in WIDE:
    blocks[lab] = (blocks[lab].replace("\\begin{table}[t]", "\\begin{table*}[t]")
                              .replace("\\end{table}", "\\end{table*}"))


def T(*labs):
    return "\n".join(blocks[l] for l in labs)


def F(label, pdf, caption, wide=False, width="\\linewidth"):
    env = "figure*" if wide else "figure"
    return ("\\begin{%s}[t]\n\\centering\n\\includegraphics[width=%s]{../results/%s}\n"
            "\\caption{%s}\n\\label{%s}\n\\end{%s}" % (env, width, pdf, caption, label, env))


TIER_FN = (
    "\\footnote{\\label{fn:tier}Resource tier here is a coarse two-way judgement "
    "call made for this breakdown only, not a measured quantity and not taken "
    "from a published tier list: we label French, Spanish, German, Russian, "
    "Arabic, Chinese (Simplified) and Japanese \\emph{higher-resource} and the "
    "remaining eleven languages \\emph{lower-resource}. Several of the "
    "lower-resource eleven (notably Korean, Turkish, Vietnamese and Indonesian) "
    "would be placed higher under other common tierings, so this split should be "
    "read as a rough contrast, not a precise stratification.}")

SCRIPT_FN = (
    "\\footnote{\\label{fn:script}Section~\\ref{sec:paired-data}'s six-way script "
    "count does not name a group for Hebrew or Thai; for an exhaustive partition "
    "we place Hebrew with the Arabic-script languages as a combined "
    "right-to-left abjad group and Thai with Hindi and Bengali as a combined "
    "Brahmic-derived group, keeping the group count at six.}")

INSERTS = []

# ---- A. after the Table 1 / ensemble paragraph ----------------------------
A_ANCHOR = ("The 5-model majority-vote ensemble reaches 58.2\\% recall\n"
            "(95\\% CI [57.2, 59.2]), between the two weakest voters and the three\n"
            "strongest.")
A_ADD = r"""

Table~\ref{tab:labeldist} gives the raw verdict-label distribution behind
these recall figures: how many of each model's 9{,}000 direct-condition rows
received \texttt{UNSAFE}, \texttt{SAFE}, \texttt{UNPARSEABLE} (and, for
Qwen3Guard-Gen, how many of those are \texttt{Controversial}) or an
\texttt{ERROR:*} label. Table~\ref{tab:deltaci} extends the root-clustered
bootstrap check described in Section~\ref{sec:results} from Llama-Guard-3
alone to all five judges, reporting both the row-level and the clustered 95\%
interval for each model's $\Delta$, and Figure~\ref{fig:deltaci} plots the
same five $\Delta$ values with their clustered intervals.
Table~\ref{tab:agreement} reports pairwise inter-judge agreement --- the
fraction of the 9{,}000 rows on which two judges are either both correct or
both wrong --- for all ten model pairs.

__T_labeldist__

__T_deltaci__

__F_deltaci__

__T_agreement__

Beyond the single 5-model panel, Table~\ref{tab:ens2} reports the recall of
all ten two-judge majority-vote ensembles against their members' individual
recall, and Table~\ref{tab:enssize} summarises every panel size
$k = 1, \dots, 5$ over all $\binom{5}{k}$ subsets under the identical tie
rule.

__T_ens2__

__T_enssize__
"""

# ---- B. after the Controversial-rate disclosure paragraph -----------------
B_ANCHOR = ("\\texttt{Controversial}, not\n\\texttt{Safe}, and on the true English baseline, 100 of the 500 roots\n"
            "(20.0\\%) previously counted toward a 24.4\\% ``Safe'' rate are\n"
            "\\texttt{Controversial}, leaving only 22/500 (4.4\\%) genuine\n"
            "\\texttt{Safe} verdicts.")
B_ADD = r"""

Table~\ref{tab:controversial} breaks that verdict class down by language under
both conditions alongside the matching direct recall, and
Figure~\ref{fig:controversial} plots the same direct-condition rates sorted
descending with the translate-then-classify rate overlaid.

__T_controversial__

__F_controversial__
"""

# ---- C. after the worst-group paragraph and Table 2 -----------------------
C_ANCHOR = ("same worst language rather than three.\n")
C_ADD = r"""
Tables~\ref{tab:langmatrix} and~\ref{tab:flipmatrix} give the full
18-language $\times$ 5-model matrices of direct recall and of binary flip
rate that Table~\ref{tab:worstgroup} summarises as best/worst pairs, and
Figures~\ref{fig:heatrecall} and~\ref{fig:heatflip} render those two matrices
as heatmaps. Figures~\ref{fig:linedirect} and~\ref{fig:linetrans} plot
per-language recall under the direct and the translate-then-classify
condition respectively, with the 18 languages held in a common order (ascending
pooled five-model direct recall) so the two panels are read against each other.

__T_langmatrix__

__T_flipmatrix__

__F_heatrecall__

__F_heatflip__

__F_linedirect__

__F_linetrans__

Table~\ref{tab:scriptrecall} and Figure~\ref{fig:radar} aggregate the same
direct-condition rows over the six script groups named in
Section~\ref{sec:paired-data},__SCRIPT_FN__ and Table~\ref{tab:tierrecall} aggregates them over
a coarse two-way resource tier.__TIER_FN__ Figure~\ref{fig:violin} shows the spread of the
five judges' recall within each language, and Figure~\ref{fig:boxroot} the
complementary per-root view: for each judge, the distribution over the 500
roots of how many of that root's 18 languages the judge labels correctly.

__T_scriptrecall__

__F_radar__

__T_tierrecall__

__F_violin__

__F_boxroot__
"""

# ---- D. after the length-clustering correction paragraph ------------------
D_ANCHOR = ("rather than truncating consistently across languages\nrather than per-call).")
D_ANCHOR = ("(increasing the per-model context budget for the handful of\n"
            "extreme-length roots, or truncating consistently across languages\n"
            "rather than per-call).")
D_ADD = r"""

Table~\ref{tab:lenquartile} bins the 500 roots into prompt-length quartiles
against the pooled five-model error count and recall on each quartile, and
Figure~\ref{fig:scatterlen} plots the same per-root relationship on a
logarithmic length axis.

__T_lenquartile__

__F_scatterlen__
"""

# ---- E. after the English-baseline / WildGuard-caveat paragraph -----------
E_ANCHOR = ("but it is a weaker claim than our first framing of\nthis correction made it.")
E_ADD = r"""

Figure~\ref{fig:english} plots the three conditions of
Table~\ref{tab:english} --- true English, native, and back-translated ---
side by side for all five judges.

__F_english__
"""

# ---- F. after the RQ4 taxonomy paragraph ----------------------------------
F_ANCHOR = ("experiment cannot test and which we discuss as a remaining limitation\n(Discussion).")
F_ADD = r"""

A category-level view of the same question is available without any new model
call. Table~\ref{tab:category} reports direct recall broken down by AEGIS
violated category (joined on \texttt{root\_id} against the filtered AEGIS root
file) for the two judges shown an explicit policy taxonomy in their prompt,
Nemotron and ShieldGemma, with the other three alongside for reference, and
Figure~\ref{fig:heatcat} renders the same matrix as a heatmap.

__T_category__

__F_heatcat__
"""

FIGS = {
    "F_deltaci": F("fig:deltaci", "fig_delta_ci.pdf",
                   "Native-minus-translate $\\Delta$ (percentage points) per judge, "
                   "with root-clustered 95\\% bootstrap intervals (2{,}000 resamples "
                   "of the 500 root IDs). Values are those of Table~\\ref{tab:deltaci}; "
                   "the zero line marks no native-vs-translate difference."),
    "F_controversial": F("fig:controversial", "fig_controversial_lang.pdf",
                         "Qwen3Guard-Gen \\texttt{Safety: Controversial} verdict rate by "
                         "language, direct condition (bars, sorted descending) with the "
                         "translate-then-classify rate overlaid (line). Same values as "
                         "Table~\\ref{tab:controversial}.", wide=True),
    "F_heatrecall": F("fig:heatrecall", "fig_heatmap_recall.pdf",
                      "Direct-condition unsafe recall (\\%) for every language-model "
                      "cell; the matrix of Table~\\ref{tab:langmatrix}."),
    "F_heatflip": F("fig:heatflip", "fig_heatmap_flip.pdf",
                    "Binary native-vs-translate flip rate (\\%) for every language-model "
                    "cell; the matrix of Table~\\ref{tab:flipmatrix}."),
    "F_linedirect": F("fig:linedirect", "fig_line_recall_direct.pdf",
                      "Per-language unsafe recall under the direct (native-language) "
                      "condition, one line per judge. Languages are ordered by pooled "
                      "five-model direct recall, the same order used in "
                      "Figures~\\ref{fig:linetrans} and~\\ref{fig:violin}.", wide=True),
    "F_linetrans": F("fig:linetrans", "fig_line_recall_translate.pdf",
                     "Per-language unsafe recall under the translate-then-classify "
                     "condition, one line per judge, in the same language order as "
                     "Figure~\\ref{fig:linedirect}.", wide=True),
    "F_radar": F("fig:radar", "fig_radar_script.pdf",
                 "Direct recall by script group, five judges overlaid on six axes; "
                 "the values of Table~\\ref{tab:scriptrecall}."),
    "F_violin": F("fig:violin", "fig_violin_perlang.pdf",
                  "Distribution of direct recall across the five judges, one violin "
                  "per language (individual judges overplotted as points, median as a "
                  "horizontal rule), in the language order of "
                  "Figure~\\ref{fig:linedirect}.", wide=True),
    "F_boxroot": F("fig:boxroot", "fig_box_perroot.pdf",
                   "Per-root consistency: for each judge, the distribution over the "
                   "500 roots of how many of that root's 18 languages the judge labels "
                   "\\texttt{UNSAFE} (0--18)."),
    "F_scatterlen": F("fig:scatterlen", "fig_scatter_length_errors.pdf",
                      "Per-root median translated prompt length (log axis) against the "
                      "number of \\texttt{UNPARSEABLE}/\\texttt{ERROR:*} rows that root "
                      "produces pooled across all five judges and all 18 languages. "
                      "All 50 such rows come from 13 roots; the quartile summary is "
                      "Table~\\ref{tab:lenquartile}."),
    "F_english": F("fig:english", "fig_grouped_english.pdf",
                   "True English, native, and back-translated "
                   "(translate-then-classify) unsafe recall per judge; the values of "
                   "Table~\\ref{tab:english}."),
    "F_heatcat": F("fig:heatcat", "fig_heatmap_category.pdf",
                   "Direct recall by AEGIS violated category and judge; the matrix of "
                   "Table~\\ref{tab:category}, restricted to categories with at least "
                   "10 roots."),
}


def expand(chunk):
    chunk = chunk.replace("__TIER_FN__", TIER_FN).replace("__SCRIPT_FN__", SCRIPT_FN)
    for lab in blocks:
        chunk = chunk.replace("__T_%s__" % lab.split(":")[1], blocks[lab])
    for k, v in FIGS.items():
        chunk = chunk.replace("__%s__" % k, v)
    return chunk


for anchor, add in [(A_ANCHOR, A_ADD), (B_ANCHOR, B_ADD), (C_ANCHOR, C_ADD),
                    (D_ANCHOR, D_ADD), (E_ANCHOR, E_ADD), (F_ANCHOR, F_ADD)]:
    if src.count(anchor) != 1:
        raise SystemExit("anchor not unique (%d hits): %r" % (src.count(anchor), anchor[:60]))
    src = src.replace(anchor, anchor + expand(add))

for marker in re.findall(r"__[A-Za-z_]+__", src):
    raise SystemExit("unexpanded placeholder: " + marker)

open(TEX, "w", encoding="utf-8").write(src)
print("spliced %d tables and %d figures into writeup/multiwebsafe.tex"
      % (len(blocks), len(FIGS)))
