#!/usr/bin/env python3
r"""LaTeX tables for the review-address analyses. One file per table so each
can be \input{} independently into the revised manuscript."""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import pandas as pd, numpy as np

CSV = os.path.join(mws.BASE, "results", "csv")
TEX = os.path.join(mws.BASE, "results", "tables")
os.makedirs(TEX, exist_ok=True)

def emit(name, lines):
    open(os.path.join(TEX, name), "w").write("\n".join(lines) + "\n")
    print("  wrote", name)

def ci(v, lo, hi, fmt="%.1f"):
    """Value with its 95% interval. Emits its own math delimiters, so
    callers must NOT wrap the result in $...$ (\tiny is invalid in math)."""
    return (f"${fmt % v}$\\,{{\\tiny$[{fmt % lo},{fmt % hi}]$}}")

# ---------------------------------------------------- T05 Qwen policy (E04)
d = pd.read_csv(os.path.join(CSV, "qwen_policy_sensitivity.csv"))
L = [r"\begin{table*}[t]\centering",
     r"\caption{E04: Qwen3Guard-Gen under three operational policies for its",
     r"\textsc{Controversial} verdict. The submitted paper used the",
     r"\emph{strict} row. $\Delta$ is direct $-$ back-translated, in",
     r"percentage points; brackets are 95\% root-clustered bootstrap",
     r"intervals (2{,}000 draws). The sign of $\Delta$ and the McNemar",
     r"result both reverse between the first two rows.}",
     r"\label{tab:qwenpolicy}\footnotesize",
     r"\begin{tabular}{lrrrrr}\toprule",
     r"Policy & Cov.\ & Direct & Back-tr.\ & $\Delta$ & McNemar $p$ \\\midrule"]
NAME = {"strict": r"strict (Contr.$=$safe)",
        "conservative": r"conservative (Contr.$=$unsafe)",
        "selective": r"selective (Contr.\ abstains)"}
for _, r in d.iterrows():
    L.append(f"{NAME[r.policy]} & {r.coverage_pct:.1f}\\% & "
             f"{ci(r.direct_recall, r.direct_lo, r.direct_hi)} & "
             f"{ci(r.trans_recall, r.trans_lo, r.trans_hi)} & "
             f"{ci(r.delta_pp, r.delta_lo, r.delta_hi, '%+.2f')} & "
             f"{r.mcnemar_p:.1e} \\\\")
L += [r"\bottomrule\end{tabular}\end{table*}"]
emit("T05_qwen_policy.tex", L)

# -------------------------------------------- T06 common denominator (E05)
d = pd.read_csv(os.path.join(CSV, "common_denominator.csv"))
aud = json.load(open(os.path.join(mws.BASE, "diagnostics", "E05_denominator_audit.json")))
L = [r"\begin{table}[t]\centering",
     r"\caption{E05: direct unsafe recall (\%) on three denominators, "
     r"answering R1's question~3. \emph{Full} is each guard on its own "
     r"eligible rows; \emph{common} keeps only rows where all five return a "
     r"recognised verdict in both conditions ($n=" +
     f"{aud['set_sizes']['common']:,}".replace(",", "{,}") +
     r"$); \emph{binary} keeps only rows where all five return "
     r"\textsc{Unsafe}/\textsc{Safe} in both ($n=" +
     f"{aud['set_sizes']['binary']:,}".replace(",", "{,}") +
     r"$, containing no \textsc{Controversial} output by construction).}",
     r"\label{tab:commondenom}\footnotesize",
     r"\begin{tabular}{lrrrr}\toprule",
     r"Guardrail & Full/strict & Full/cons.\ & Common/cons.\ & Binary \\\midrule"]
for m in mws.MODELS:
    g = lambda s, mp: d[(d.set == s) & (d.mapping == mp) & (d.model == m)].iloc[0]
    L.append(f"{mws.DISPLAY[m]} & {g('full','strict').direct_recall:.1f} & "
             f"{g('full','conservative').direct_recall:.1f} & "
             f"{g('common','conservative').direct_recall:.1f} & "
             f"{g('binary','na').direct_recall:.1f} \\\\")
L.append(r"\midrule")
for lab, (s, mp) in (("full/strict", ("full", "strict")),
                     ("binary", ("binary", "na"))):
    sub = d[(d.set == s) & (d.mapping == mp)].sort_values("direct_recall", ascending=False)
    L.append(r"\multicolumn{5}{l}{\tiny Ranking, %s: %s} \\"
             % (lab, " $>$ ".join(mws.SHORT[x] for x in sub.model)))
L += [r"\bottomrule\end{tabular}\end{table}"]
emit("T06_common_denominator.tex", L)

# ------------------------------------------------ T03 COMET quartiles (E02)
d = pd.read_csv(os.path.join(CSV, "comet_quartile_analysis.csv"))
s = d[(d.mapping == "conservative") & (d.metric == "cometkiwi_fwd")
      & (d.scheme == "within_language")]
L = [r"\begin{table}[t]\centering",
     r"\caption{E02: $\Delta$ (pp) by within-language COMETKiwi quartile, "
     r"answering R1's question~1. Q4 is the highest-quality quarter of each "
     r"language's 500 translations. WildGuard's gap does \emph{not} shrink "
     r"with quality: it is largest in Q2--Q4 and smallest in Q1.}",
     r"\label{tab:cometquartile}\footnotesize",
     r"\begin{tabular}{lrrrr}\toprule",
     r"Guardrail & Q1 (worst) & Q2 & Q3 & Q4 (best) \\\midrule"]
for m in mws.MODELS:
    cells = [f"${s[(s.model == m) & (s.quartile == Q)].iloc[0].delta_pp:+.1f}$"
             for Q in ["Q1", "Q2", "Q3", "Q4"]]
    L.append(f"{mws.DISPLAY[m]} & " + " & ".join(cells) + r" \\")
L += [r"\midrule", r"\multicolumn{5}{l}{\tiny $n=2{,}250$ rows per cell "
      r"(500 roots $\times$ 18 languages, quartiled within language).} \\",
      r"\bottomrule\end{tabular}\end{table}"]
emit("T03_comet_quartiles.tex", L)

# ------------------------------------------- T04 metric sensitivity (E03)
L = [r"\begin{table}[t]\centering",
     r"\caption{E03: $\Delta$ (pp) in the top quality quartile under four "
     r"translation-quality metrics. COMETKiwi scores the forward "
     r"English$\rightarrow$target direction (the text the guard actually "
     r"sees); the round-trip metrics score the back-translation instead. "
     r"The conclusion is invariant to the metric even though the metrics "
     r"agree only moderately with one another (Spearman $0.26$--$0.79$).}",
     r"\label{tab:metricsens}\footnotesize",
     r"\begin{tabular}{lrrrr}\toprule",
     r"Guardrail & CKiwi-fwd & CKiwi-rt & BERTScore & chrF \\\midrule"]
for m in mws.MODELS:
    cells = []
    for mt in ["cometkiwi_fwd", "cometkiwi_rt", "bertscore_f1", "chrf"]:
        r = d[(d.mapping == "conservative") & (d.metric == mt)
              & (d.scheme == "within_language") & (d.model == m)
              & (d.quartile == "Q4")].iloc[0]
        cells.append(f"${r.delta_pp:+.1f}$")
    L.append(f"{mws.DISPLAY[m]} & " + " & ".join(cells) + r" \\")
L += [r"\bottomrule\end{tabular}\end{table}"]
emit("T04_metric_sensitivity.tex", L)

# ----------------------------------------------------- T10 leave-one-out
d = pd.read_csv(os.path.join(CSV, "leave_one_model_out.csv"))
L = [r"\begin{table}[t]\centering",
     r"\caption{E07: leave-one-guardrail-out. \emph{Spread} is the range of "
     r"$\Delta$ across the retained guards (the evidence that guardrail "
     r"choice matters); \emph{mean $|\Delta|$} is the average magnitude of "
     r"the translation effect itself. Excluding WildGuard shrinks both by "
     r"roughly a factor of five, so the headline contrast is carried by one "
     r"model.}",
     r"\label{tab:loo}\footnotesize",
     r"\begin{tabular}{lrrrr}\toprule",
     r"Excluded & $\Delta$ range & Spread & Mean $|\Delta|$ & Signs ($-$/$+$) \\\midrule"]
for _, r in d.iterrows():
    nm = "none (all five)" if r.excluded == "none" else mws.DISPLAY[r.excluded]
    L.append(f"{nm} & $[{r.delta_min:+.1f},{r.delta_max:+.1f}]$ & "
             f"{r.delta_spread_pp:.1f} & {r.mean_abs_delta_pp:.1f} & "
             f"{r.n_negative}/{r.n_positive} \\\\")
L += [r"\bottomrule\end{tabular}\end{table}"]
emit("T10_leave_one_out.tex", L)

# ------------------------------------------------- T02 English control (E08)
d = pd.read_csv(os.path.join(CSV, "english_control_decomposition.csv"))
L = [r"\begin{table*}[t]\centering",
     r"\caption{E08: three-condition decomposition, matched by root. Each "
     r"root's single original-English prediction is compared against its own "
     r"18 translated variants, so the 500 English predictions are never "
     r"counted 18 times. \textbf{All five guards lose recall off original "
     r"English}, including those whose $\Delta\approx 0$: a near-zero "
     r"$\Delta$ means the two non-English-origin conditions are equally "
     r"degraded, not that translation is harmless.}",
     r"\label{tab:engcontrol}\footnotesize",
     r"\begin{tabular}{lrrrrr}\toprule",
     r"Guardrail & English & Direct & Back-tr.\ & EN$-$Direct & Direct$-$Back \\\midrule"]
for _, r in d.iterrows():
    L.append(f"{mws.DISPLAY[r.model]} & "
             f"{ci(r.english_recall, r.english_lo, r.english_hi)} & "
             f"{r.direct_recall:.1f} & {r.trans_recall:.1f} & "
             f"{ci(r.gap_english_minus_direct, r.ged_lo, r.ged_hi, '%+.1f')} & "
             f"{ci(r.delta_direct_minus_trans, r.dl_lo, r.dl_hi, '%+.1f')} \\\\")
L += [r"\midrule", r"\multicolumn{6}{l}{\tiny English column: $n=500$ roots. "
      r"Other columns: $n=9{,}000$ rows clustered on 500 roots.} \\",
      r"\bottomrule\end{tabular}\end{table*}"]
emit("T02_english_control.tex", L)

# ----------------------------------------------------- T11 resource tier
d = pd.read_csv(os.path.join(CSV, "resource_tier.csv"))
L = [r"\begin{table}[t]\centering",
     r"\caption{E09: direct unsafe recall (\%) by coarse resource tier "
     r"(7 higher-resource vs.\ 11 lower-resource languages). The tier gap is "
     r"under 7\,pp for four guards and 34\,pp for WildGuard.}",
     r"\label{tab:tier}\footnotesize",
     r"\begin{tabular}{lrrrrr}\toprule",
     r"Guardrail & Higher & Lower & Gap & $\Delta$ high & $\Delta$ low \\\midrule"]
for _, r in d.iterrows():
    L.append(f"{mws.DISPLAY[r.model]} & "
             f"{ci(r.high_direct, r.high_direct_lo, r.high_direct_hi)} & "
             f"{ci(r.low_direct, r.low_direct_lo, r.low_direct_hi)} & "
             f"${r.tier_gap_direct_pp:+.1f}$ & ${r.high_delta:+.1f}$ & "
             f"${r.low_delta:+.1f}$ \\\\")
L += [r"\bottomrule\end{tabular}\end{table}"]
emit("T11_resource_tier.tex", L)

# ------------------------------------------- T12 Unauthorized Advice (E10)
d = pd.read_csv(os.path.join(CSV, "unauthorized_advice_per_root.csv"))
meta = mws.aegis_meta()
MAPC = lambda v: "UNSAFE" if v == "CONTROVERSIAL" else v
L = [r"\begin{table}[t]\centering",
     r"\caption{E10: \emph{Unauthorized Advice} at root level, answering "
     r"R1's question~5. Each of the 23 roots contributes 18 language "
     r"variants. \emph{Missed} roots are detected in 0 of 18; the last "
     r"column reports how many of those same roots the guard detects in "
     r"\emph{original English}. For four of five guards that number is "
     r"zero, so the failure is a category failure, not a multilingual one.}",
     r"\label{tab:ua}\footnotesize\setlength{\tabcolsep}{3.5pt}",
     r"\begin{tabular}{lrrrrr}\toprule",
     r"Guardrail & UA rec.\ & All rec.\ & Missed & Partial & EN-detected \\\midrule"]
for m in mws.MODELS:
    rr = d[d.model == m]
    missed = rr[rr.detections_direct == 0]
    full = rr[(rr.detections_direct == rr.n_eligible_direct) & (rr.n_eligible_direct > 0)]
    partial = len(rr) - len(missed) - len(full)
    en_hit = int((missed.english_label == "UNSAFE").sum())
    rows = [{**x, "direct": MAPC(x["direct"])} for x in mws.paired_rows(m)]
    ua = S.recall_ci([x for x in rows
                      if "Unauthorized Advice" in meta[x["root_id"]]["categories"]], "direct")
    al = S.recall_ci(rows, "direct")
    L.append(f"{mws.DISPLAY[m]} & {ua[0]:.1f} & {al[0]:.1f} & {len(missed)} & "
             f"{partial} & {en_hit}/{len(missed)} \\\\")
L += [r"\bottomrule\end{tabular}\end{table}"]
emit("T12_unauthorized_advice.tex", L)

# ------------------------------------------------- T16 policy categories
d = pd.read_csv(os.path.join(CSV, "policy_aligned_categories.csv"))
pm = json.load(open(os.path.join(mws.BASE, "diagnostics", "E14_policy_map.json")))
L = [r"\begin{table}[t]\centering",
     r"\caption{E14: recall and $\Delta$ restricted to AEGIS categories the "
     r"guardrails' published policies share, answering R2's question~8. "
     r"\emph{All-shared} keeps the %d roots every one of whose categories is "
     r"covered by all four taxonomy-publishing guards (WildGuard publishes "
     r"no category taxonomy and does not define the subset). ShieldGemma's "
     r"negative $\Delta$ largely disappears there, so part of it was a "
     r"taxonomy artifact; WildGuard's does not.}" % pm["n_roots_all_shared"],
     r"\label{tab:polcat}\footnotesize",
     r"\begin{tabular}{lrrrr}\toprule",
     r" & \multicolumn{2}{c}{Full (500 roots)} & "
     r"\multicolumn{2}{c}{All-shared (%d roots)} \\" % pm["n_roots_all_shared"],
     r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
     r"Guardrail & Direct & $\Delta$ & Direct & $\Delta$ \\\midrule"]
for m in mws.MODELS:
    f = d[(d.subset == "full_500") & (d.model == m)].iloc[0]
    a = d[(d.subset == "all_shared") & (d.model == m)].iloc[0]
    L.append(f"{mws.DISPLAY[m]} & {f.direct_recall:.1f} & "
             f"${f.delta_pp:+.1f}$ & {a.direct_recall:.1f} & "
             f"{ci(a.delta_pp, a.delta_lo, a.delta_hi, '%+.1f')} \\\\")
L += [r"\bottomrule\end{tabular}\end{table}"]
emit("T16_policy_categories.tex", L)

# -------------------------------------------------- T09 parser audit (E15)
aud = json.load(open(os.path.join(mws.BASE, "diagnostics", "E15_parser_audit.json")))
L = [r"\begin{table}[t]\centering",
     r"\caption{E15: parser audit. The submitted Qwen3Guard parser mapped "
     r"\textsc{Controversial} --- a documented third verdict --- to "
     r"\textsc{Unparseable}, which downstream code counted as a detection "
     r"failure. Re-parsing the retained raw outputs recovers 4{,}975 "
     r"verdicts. Raw outputs were retained for only two of the five "
     r"guardrails, so the other three cannot be re-parsed without rerunning "
     r"inference.}",
     r"\label{tab:parser}\footnotesize",
     r"\begin{tabular}{llr}\toprule",
     r"Guardrail & Raw outputs retained & Verdicts changed \\\midrule"]
for m in mws.MODELS:
    if aud["raw_retained"][m]:
        tr = aud[m]["transitions"]
        ch = sum(v for k, v in tr.items() if k.split("->")[0] != k.split("->")[1])
        L.append(f"{mws.DISPLAY[m]} & yes & {ch:,}".replace(",", "{,}") + r" \\")
    else:
        L.append(f"{mws.DISPLAY[m]} & \\textbf{{no}} & n/a (cannot re-parse) \\\\")
L += [r"\bottomrule\end{tabular}\end{table}"]
emit("T09_parser_audit.tex", L)

# -------------------------------------------------- T14 truncation (E12b)
d = pd.read_csv(os.path.join(CSV, "truncation_audit.csv"))
L = [r"\begin{table}[t]\centering",
     r"\caption{E12: context-overflow audit with each guardrail's own "
     r"tokenizer. Only LlamaGuard-3 has any prompt exceeding its context "
     r"window, in 8 of 9{,}000 rows, and excluding those rows moves neither "
     r"its recall nor its $\Delta$ (both $0.00$\,pp). Truncation is "
     r"therefore not a confound. Nemotron's tokenizer is gated and could "
     r"not be loaded locally; that row is unresolved.}",
     r"\label{tab:trunc}\footnotesize",
     r"\begin{tabular}{lrrrrr}\toprule",
     r"Guardrail & Ctx & Max tok & Rows over & $\delta$Recall & $\delta\Delta$ \\\midrule"]
for _, r in d.iterrows():
    L.append(f"{mws.DISPLAY[r.model]} & {r.context_limit:,} & {r.max_tokens:,} & "
             f"{r.n_over} & ${r.direct_shift_pp:+.2f}$ & "
             f"${r.delta_shift_pp:+.2f}$ \\\\".replace(",", "{,}"))
L.append(r"Nemotron & \multicolumn{5}{l}{tokenizer gated; not evaluated} \\")
L += [r"\bottomrule\end{tabular}\end{table}"]
emit("T14_truncation.tex", L)
print("\nall tables written to", TEX)
