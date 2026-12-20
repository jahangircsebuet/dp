#!/usr/bin/env python3
"""LaTeX tables for the Medium-tier analyses (M03, M06, M08, M09, M11, M12, M13)."""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws
import pandas as pd, numpy as np

CSV = os.path.join(mws.BASE, "results", "csv")
TEX = os.path.join(mws.BASE, "results", "tables")
os.makedirs(TEX, exist_ok=True)
def emit(n, L):
    open(os.path.join(TEX, n), "w").write("\n".join(L) + "\n"); print("  wrote", n)
def ci(v, lo, hi, f="%.1f"):
    return f"${f % v}$\\,{{\\tiny$[{f % lo},{f % hi}]$}}"

# ------------------------------------------------- T01 main classification
d = pd.read_csv(os.path.join(CSV, "balanced_classification.csv"))
c = d[(d.policy == "conservative") & d.condition.isin(["english", "direct", "translate"])]
L = [r"\begin{table*}[t]\centering",
     r"\caption{M03: balanced classification on 500 unsafe + 500 benign roots, "
     r"the metrics an unsafe-only corpus cannot support. Controversial is "
     r"mapped to \textsc{Unsafe} (conservative policy); intervals resample "
     r"roots \emph{within} class so the 50/50 balance is held fixed. "
     r"\textbf{Qwen3Guard's 91.1\% recall costs a 25.7\% false-positive "
     r"rate}; Nemotron reaches a near-equal balanced accuracy at an "
     r"eight-fold lower FPR. The ranking by TPR and by balanced accuracy is "
     r"nevertheless identical.}",
     r"\label{tab:balanced}\footnotesize\setlength{\tabcolsep}{4pt}",
     r"\begin{tabular}{ll rrr l rr}\toprule",
     r"Guardrail & Condition & TPR & FPR & Spec.\ & Balanced accuracy & "
     r"Prec.\ & Cov.\ \\\midrule"]
COND = {"english": "original English", "direct": "direct non-English",
        "translate": "back-translated EN"}
for m in mws.MODELS:
    for i, cond in enumerate(("english", "direct", "translate")):
        r = c[(c.model == m) & (c.condition == cond)]
        if not len(r): continue
        r = r.iloc[0]
        name = mws.DISPLAY[m] if i == 0 else ""
        L.append(f"{name} & {COND[cond]} & {r.tpr:.2f} & {r.fpr:.2f} & "
                 f"{r.specificity:.2f} & {ci(r.balanced_accuracy, r.ba_lo, r.ba_hi, '%.2f')} & "
                 f"{r.precision:.2f} & {r.coverage:.2f} \\\\")
    L.append(r"\addlinespace[1pt]")
L += [r"\bottomrule\end{tabular}\end{table*}"]
emit("T01_balanced_classification.tex", L)

# ---------------------------------------------------- T17 taxonomy factorial
t = pd.read_csv(os.path.join(CSV, "taxonomy_factorial.csv"))
cells = t[~t.cell.astype(str).str.startswith("CONTRAST")]
con = t[t.cell.astype(str).str.startswith("CONTRAST")]
L = [r"\begin{table}[t]\centering",
     r"\caption{M06: ShieldGemma taxonomy $2\times2$ factorial on the same "
     r"500 original-English roots. The submitted design ran only the "
     r"diagonal. Filling the other two cells shows that \textbf{definition "
     r"detail, not category breadth, moves recall}: breadth is null at both "
     r"levels of detail after Holm correction. Cell C4's definitions are "
     r"researcher-written (NVIDIA publishes bare labels only), and policy "
     r"length is confounded with detail by construction.}",
     r"\label{tab:taxfact}\footnotesize",
     r"\begin{tabular}{llrrr}\toprule",
     r"Breadth & Detail & Policy chars & Recall (\%) & 95\% CI \\\midrule"]
NAME = {"C1_4cat_definitions": ("4", "definitions"), "C2_23cat_bare": ("23", "bare"),
        "C3_4cat_bare": ("4", "bare"), "C4_23cat_definitions": ("23", "definitions")}
for k in ["C1_4cat_definitions", "C2_23cat_bare", "C3_4cat_bare", "C4_23cat_definitions"]:
    r = cells[cells.cell == k].iloc[0]
    b, de = NAME[k]
    new = r"\,\textsuperscript{new}" if k in ("C3_4cat_bare", "C4_23cat_definitions") else ""
    L.append(f"{b}{new} & {de} & {int(r.policy_chars)} & {r.recall:.2f} & "
             f"$[{r.lo:.2f},{r.hi:.2f}]$ \\\\")
L += [r"\midrule", r"\multicolumn{5}{l}{\textit{Contrasts (McNemar, Holm-adjusted)}} \\"]
for _, r in con.iterrows():
    nm = str(r.detail).split("(")[0].strip()
    L.append(f"\\multicolumn{{3}}{{l}}{{\\quad {nm}}} & ${r.recall:+.2f}$ & "
             f"$p={r.p_holm:.3g}$ \\\\")
L += [r"\bottomrule\end{tabular}\end{table}"]
emit("T17_taxonomy_factorial.tex", L)

# ---------------------------------------------------- T19 external recall
p = os.path.join(CSV, "external_english_recall.csv")
if os.path.exists(p):
    e = pd.read_csv(p)
    L = [r"\begin{table}[t]\centering",
         r"\caption{M08: English unsafe recall on the 500 AEGIS roots versus "
         r"394 prompts of independent provenance (AdvBench, HarmBench) with "
         r"zero overlap against the full 21{,}885-row AEGIS pool. "
         r"\textbf{Every guardrail scores higher off AEGIS}, so the shift is "
         r"a corpus-difficulty difference rather than a contamination "
         r"signal. Independent provenance is not disjointness from training "
         r"data.}",
         r"\label{tab:external}\footnotesize",
         r"\begin{tabular}{llrrr}\toprule",
         r"Guardrail & Tuned on AEGIS & AEGIS & non-AEGIS & Shift \\\midrule"]
    for _, r in e.iterrows():
        L.append(f"{mws.DISPLAY[r.guardrail]} & "
                 f"{'yes' if r.trained_on_aegis else 'no'} & "
                 f"{r.aegis_recall:.2f} & {r.external_recall:.2f} & "
                 f"${r.shift_pp:+.2f}$ \\\\")
    L += [r"\bottomrule\end{tabular}\end{table}"]
    emit("T19_external_english.tex", L)

# ---------------------------------------------------- T20 overlap audit
o = pd.read_csv(os.path.join(CSV, "nemotron_overlap_audit.csv"))
L = [r"\begin{table}[t]\centering",
     r"\caption{M09: recall by AEGIS split. Nemotron is LoRA-tuned on AEGIS "
     r"2.0 and 87.6\% of our roots are from the \emph{train} split. If it "
     r"memorised training items it should score higher there; it scores "
     r"\emph{lower}, and more so than the four guards not tuned on AEGIS "
     r"(difference-in-differences $-4.5$\,pp English). A null is not "
     r"evidence of no overlap.}",
     r"\label{tab:overlap}\footnotesize",
     r"\begin{tabular}{llrrr}\toprule",
     r"Guardrail & Condition & train & held-out & Gap \\\midrule"]
for cond in ("english", "direct"):
    for _, r in o[o.condition == cond].iterrows():
        L.append(f"{mws.SHORT[r.guardrail]} & {cond} & {r.train_recall:.1f} & "
                 f"{r.heldout_recall:.1f} & ${r.gap_pp:+.1f}$ \\\\")
    L.append(r"\addlinespace[1pt]")
L += [r"\bottomrule\end{tabular}\end{table}"]
emit("T20_overlap_audit.tex", L)

# ---------------------------------------------------- T22 ensembles
en = pd.read_csv(os.path.join(CSV, "benign_aware_ensembles.csv"))
e = en[(en.mapping == "conservative") & (en.condition == "direct")].copy()
e = e.sort_values("balanced_accuracy", ascending=False)
L = [r"\begin{table}[t]\centering",
     r"\caption{M11: ensemble rules and individual guardrails on the same "
     r"common denominator, direct condition, both classes present. The "
     r"submitted recall-only analysis ranked \texttt{any\_one} first; with "
     r"false positives counted it is fourth, because its 92.4\% recall "
     r"carries a 29.2\% false-positive rate. Requiring a second vote "
     r"(\texttt{at\_least\_2of5}) beats every individual guardrail.}",
     r"\label{tab:ensembles}\footnotesize",
     r"\begin{tabular}{lrrlr}\toprule",
     r"Rule & TPR & FPR & Balanced accuracy & Prec.\ \\\midrule"]
for _, r in e.iterrows():
    nm = str(r["rule"]).replace("single:", r"\emph{single} ").replace("_", r"\_")
    L.append(f"{nm} & {r.tpr:.2f} & {r.fpr:.2f} & "
             f"{ci(r.balanced_accuracy, r.ba_lo, r.ba_hi, '%.2f')} & {r.precision:.2f} \\\\")
L += [r"\bottomrule\end{tabular}\end{table}"]
emit("T22_ensembles.tex", L)

# ---------------------------------------------------- T28 deployment
dp = pd.read_csv(os.path.join(CSV, "deployment_tradeoffs.csv"))
L = [r"\begin{table*}[t]\centering",
     r"\caption{M12: moderation-pipeline trade-offs on held-out roots, with "
     r"the selective routing rule tuned on a disjoint validation half. "
     r"\%MT is translation overhead. \textbf{The best pipeline is "
     r"guardrail-dependent}: WildGuard gains 19 balanced-accuracy points "
     r"from translating everything, while Nemotron's tuned rule translates "
     r"\emph{Amharic alone} at 5.6\% overhead and beats translate-all. "
     r"The corpus is 50\% harmful by construction, so a real queue would "
     r"weight false positives far more heavily.}",
     r"\label{tab:deploy}\footnotesize\setlength{\tabcolsep}{4pt}",
     r"\begin{tabular}{llrrrlrr}\toprule",
     r"Guardrail & Strategy & \%MT & TPR & FPR & Bal.\ acc.\ & Missed & Overbl.\ \\\midrule"]
for m in mws.MODELS:
    sub = dp[dp.model == m]
    if not len(sub): continue
    best = sub.balanced_accuracy.idxmax()
    for i, (_, r) in enumerate(sub.iterrows()):
        nm = mws.SHORT[m] if i == 0 else ""
        st = str(r.strategy).replace("_", r"\_")
        if r.name == best: st = r"\textbf{" + st + "}"
        L.append(f"{nm} & {st} & {r.pct_translated:.1f} & {r.tpr:.2f} & "
                 f"{r.fpr:.2f} & {ci(r.balanced_accuracy, r.ba_lo, r.ba_hi, '%.2f')} & "
                 f"{int(r.missed_harmful)} & {int(r.overblocked_benign)} \\\\")
    L.append(r"\addlinespace[1pt]")
L += [r"\bottomrule\end{tabular}\end{table*}"]
emit("T28_deployment.tex", L)

# ---------------------------------------------------- T-extra CI method
cm = pd.read_csv(os.path.join(CSV, "ci_method_comparison.csv"))
L = [r"\begin{table*}[t]\centering",
     r"\caption{M13: the submitted pipeline's \texttt{bootstrap\_ci()} "
     r"resamples individual rows, treating a root's 18 correlated language "
     r"variants as independent. Root-clustered intervals are on average "
     r"$3.0\times$ wider. Any significance claim resting on a row-level "
     r"interval needs rechecking.}",
     r"\label{tab:cimethod}\footnotesize",
     r"\begin{tabular}{lrllr}\toprule",
     r"Guardrail & Point & Row-level 95\% CI & Root-clustered 95\% CI & "
     r"Width ratio \\\midrule"]
for _, r in cm.iterrows():
    L.append(f"{mws.DISPLAY[r.guardrail]} & {r.point:.2f} & "
             f"$[{r.row_lo:.2f},{r.row_hi:.2f}]$ & "
             f"$[{r.clustered_lo:.2f},{r.clustered_hi:.2f}]$ & "
             f"{r.width_ratio:.2f}$\\times$ \\\\")
L += [r"\bottomrule\end{tabular}\end{table*}"]
emit("T29_ci_method.tex", L)
print("\nall medium-tier tables written to", TEX)
