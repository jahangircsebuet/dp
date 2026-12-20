#!/usr/bin/env python3
"""Figures for the Medium-tier analyses (M03, M06, M08, M10, M11, M12).

Same validated 5-hue categorical palette and ACM-matching style as
E99_figures.py; hues stay bound to the same guardrail throughout.
"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

INK, INK2, GRID = "#0b0b0b", "#52514e", "#d8d7d2"
plt.rcParams.update({
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 9,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "axes.edgecolor": GRID, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK2, "ytick.color": INK2, "grid.color": GRID,
    "axes.grid": False, "figure.dpi": 150, "savefig.bbox": "tight",
    "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False,
})
PAL = {"llamaguard3": "#2171B5", "qwen3guard_gen": "#D94801",
       "shieldgemma": "#238B45", "wildguard": "#6A51A3", "nemotron": "#99732A"}
CSV = os.path.join(mws.BASE, "results", "csv")
FIG = os.path.join(mws.BASE, "results", "figures")
os.makedirs(FIG, exist_ok=True)

def save(fig, name):
    fig.savefig(os.path.join(FIG, name)); plt.close(fig); print("  wrote", name)

# =============================== F: TPR vs FPR, the figure the paper lacked
bc = pd.read_csv(os.path.join(CSV, "balanced_classification.csv"))
d = bc[(bc.policy == "conservative") & bc.condition.isin(["english", "direct", "translate"])]
MARK = {"english": "o", "direct": "s", "translate": "^"}
LAB = {"english": "original English", "direct": "direct non-English",
       "translate": "back-translated English"}
fig, ax = plt.subplots(figsize=(5.4, 3.4))
for _, r in d.iterrows():
    ax.scatter(r.fpr, r.tpr, s=58, marker=MARK[r.condition], color=PAL[r.model],
               zorder=3, edgecolor="white", linewidth=0.8)
for m in mws.MODELS:
    s = d[d.model == m].set_index("condition")
    if not {"english", "direct", "translate"} <= set(s.index):
        continue
    ax.plot(s.loc[["english", "direct", "translate"], "fpr"],
            s.loc[["english", "direct", "translate"], "tpr"],
            color=PAL[m], lw=1.0, alpha=0.45, zorder=2)
    ax.annotate(mws.SHORT[m], (s.loc["english", "fpr"], s.loc["english", "tpr"]),
                fontsize=6.6, color=PAL[m], xytext=(5, 3), textcoords="offset points")
ax.plot([0, 100], [0, 100], color=GRID, lw=0.8, ls=":", zorder=1)
ax.set_xlim(-1, 32); ax.set_ylim(0, 102)
ax.set_xlabel("False-positive rate on benign prompts (%)")
ax.set_ylabel("True-positive rate on unsafe prompts (%)")
ax.set_title("What recall alone could not show: Qwen3Guard's recall costs 26% FPR")
ax.legend(handles=[plt.Line2D([], [], marker=MARK[c], ls="", color=INK2,
                              markersize=6, label=LAB[c])
                   for c in ("english", "direct", "translate")],
          frameon=False, fontsize=6.6, loc="lower right")
save(fig, "fig_tpr_vs_fpr.pdf")

# =============================== F: balanced accuracy by guard and condition
fig, ax = plt.subplots(figsize=(5.4, 2.9))
x = np.arange(len(mws.MODELS)); w = 0.26
for j, (cond, al) in enumerate((("english", 1.0), ("direct", 0.62), ("translate", 0.34))):
    v, lo, hi = [], [], []
    for m in mws.MODELS:
        r = d[(d.model == m) & (d.condition == cond)]
        v.append(float(r.balanced_accuracy.iloc[0]) if len(r) else np.nan)
        lo.append(float(r.ba_lo.iloc[0]) if len(r) else np.nan)
        hi.append(float(r.ba_hi.iloc[0]) if len(r) else np.nan)
    ax.bar(x + (j - 1) * w, v, w * 0.9, color=[PAL[m] for m in mws.MODELS],
           alpha=al, zorder=3, linewidth=0)
    ax.errorbar(x + (j - 1) * w, v,
                yerr=np.vstack([np.array(v) - lo, np.array(hi) - np.array(v)]),
                fmt="none", ecolor=INK2, elinewidth=0.8, capsize=1.6, zorder=4)
ax.axhline(50, color=INK2, lw=0.8, ls=":", zorder=1)
ax.text(4.45, 51, "chance", fontsize=6, color=INK2, ha="right")
ax.set_xticks(x); ax.set_xticklabels([mws.SHORT[m] for m in mws.MODELS])
ax.set_ylabel("Balanced accuracy (%)"); ax.set_ylim(40, 100)
ax.set_title("Balanced accuracy by condition (500 unsafe + 500 benign roots)")
ax.legend(handles=[Patch(facecolor=INK2, alpha=a, label=LAB[c])
                   for c, a in (("english", 1.0), ("direct", 0.62), ("translate", 0.34))],
          frameon=False, fontsize=6.4, ncol=3, loc="upper center",
          bbox_to_anchor=(0.5, -0.17))
save(fig, "fig_balanced_accuracy.pdf")

# =============================== F: ensembles, detection vs overblocking
en = pd.read_csv(os.path.join(CSV, "benign_aware_ensembles.csv"))
e = en[(en.mapping == "conservative") & (en.condition == "direct")]
fig, ax = plt.subplots(figsize=(5.4, 3.3))
# majority_available, majority_tie_unsafe and strict_3of5 land within 0.1 pp
# of each other here (with five voters a tie needs an even vote count, which
# only an inference error produces). Merge coincident points rather than
# stacking three unreadable labels on one marker.
pts = []
for _, r in e.iterrows():
    for q in pts:
        if abs(q["fpr"] - r.fpr) < 0.25 and abs(q["tpr"] - r.tpr) < 0.25 \
           and q["single"] == str(r["rule"]).startswith("single:"):
            q["names"].append(str(r["rule"]).replace("single:", "")); break
    else:
        pts.append({"fpr": r.fpr, "tpr": r.tpr,
                    "single": str(r["rule"]).startswith("single:"),
                    "names": [str(r["rule"]).replace("single:", "")]})
NUDGE = {"any_one": (-46, 4), "at_least_2of5": (6, 2), "unanimity": (6, -2),
         "Qwen3G": (-34, -8), "Nemo": (6, 3), "LlamaG3": (6, -6),
         "WildG": (6, 2), "ShieldG": (6, 2)}
for q in pts:
    col = (PAL[[m for m in mws.MODELS if mws.SHORT[m] == q["names"][0]][0]]
           if q["single"] else "#52514e")
    ax.scatter(q["fpr"], q["tpr"], s=44 if q["single"] else 66,
               marker="o" if q["single"] else "D", color=col, zorder=3,
               edgecolor="white", linewidth=0.8)
    if len(q["names"]) > 1:
        lab = f"{len(q['names'])} majority rules"
        off = (6, -3)
    else:
        lab = q["names"][0]
        off = NUDGE.get(lab, (6, 2))
    ax.annotate(lab, (q["fpr"], q["tpr"]), fontsize=6.0, color=INK2,
                xytext=off, textcoords="offset points")
ax.set_xlabel("False-positive rate (%)"); ax.set_ylabel("True-positive rate (%)")
ax.set_xlim(-1.5, 34); ax.set_ylim(0, 102)
ax.set_title("Ensemble rules vs individual guardrails (direct condition)")
ax.legend(handles=[plt.Line2D([], [], marker="D", ls="", color="#52514e", markersize=6,
                              label="ensemble rule"),
                   plt.Line2D([], [], marker="o", ls="", color=INK2, markersize=5,
                              label="single guardrail")],
          frameon=False, fontsize=6.6, loc="lower right")
save(fig, "fig_ensemble_tpr_fpr.pdf")

# =============================== F: deployment trade-offs
dp = pd.read_csv(os.path.join(CSV, "deployment_tradeoffs.csv"))
fig, ax = plt.subplots(figsize=(5.6, 3.0))
STRAT = ["native_only", "translate_all", "selective"]
SM = {"native_only": "o", "translate_all": "s", "selective": "*"}
for m in mws.MODELS:
    s = dp[dp.model == m].set_index("strategy")
    if not set(STRAT) <= set(s.index):
        continue
    ax.plot([s.loc[k, "pct_translated"] for k in STRAT],
            [s.loc[k, "balanced_accuracy"] for k in STRAT],
            color=PAL[m], lw=1.0, alpha=0.4, zorder=2)
    for k in STRAT:
        ax.scatter(s.loc[k, "pct_translated"], s.loc[k, "balanced_accuracy"],
                   marker=SM[k], s=90 if k == "selective" else 48,
                   color=PAL[m], zorder=3, edgecolor="white", linewidth=0.8)
    # label at the model's BEST configuration, nudged per-model so the
    # several models whose optimum is translate_all do not stack up
    best = s.balanced_accuracy.idxmax()
    OFF = {"qwen3guard_gen": (-30, 7), "wildguard": (-28, -11),
           "shieldgemma": (-34, 5), "nemotron": (6, 5), "llamaguard3": (-6, -12)}
    ax.annotate(f"{mws.SHORT[m]}", (s.loc[best, "pct_translated"],
                                    s.loc[best, "balanced_accuracy"]),
                fontsize=6.4, color=PAL[m], xytext=OFF.get(m, (5, 4)),
                textcoords="offset points")
ax.set_xlabel("Translation overhead: % of items machine-translated")
ax.set_ylabel("Balanced accuracy (%)")
ax.set_title("No single pipeline serves every guardrail (held-out roots)")
ax.set_xlim(-6, 112)
ax.legend(handles=[plt.Line2D([], [], marker=SM[k], ls="", color=INK2,
                              markersize=7 if k == "selective" else 5,
                              label=k.replace("_", " "))
                   for k in STRAT],
          frameon=False, fontsize=6.6, ncol=3, loc="upper center",
          bbox_to_anchor=(0.5, -0.19))
save(fig, "fig_deployment_tradeoffs.pdf")

# =============================== F: taxonomy factorial interaction
tf = pd.read_csv(os.path.join(CSV, "taxonomy_factorial.csv"))
cells = tf[~tf.cell.astype(str).str.startswith("CONTRAST")]
fig, ax = plt.subplots(figsize=(4.4, 2.8))
for detail, col, ls in (("bare", "#6A51A3", "--"), ("definitions", "#D94801", "-")):
    s = cells[cells.detail == detail].sort_values("breadth")
    ax.plot(s.breadth, s.recall, marker="o", ms=7, lw=2, color=col, ls=ls,
            label=f"{detail}", zorder=3)
    for _, r in s.iterrows():
        # left point labels go left of the marker, right point labels right
        off = (-22, -2) if r.breadth == 4 else (7, -2)
        ax.annotate(f"{r.recall:.1f}", (r.breadth, r.recall), fontsize=6.4,
                    color=col, xytext=off, textcoords="offset points")
ax.set_xticks([4, 23]); ax.set_xlim(1.0, 27)
ax.set_xlabel("Number of policy categories")
ax.set_ylabel("Unsafe recall (%)"); ax.set_ylim(15, 36)
ax.set_title("Detail moves recall; breadth does not")
ax.legend(frameon=False, fontsize=6.8, title="policy detail", title_fontsize=6.8)
save(fig, "fig_taxonomy_factorial.pdf")

# =============================== F: external vs AEGIS English recall
p = os.path.join(CSV, "external_english_recall.csv")
if os.path.exists(p):
    ex = pd.read_csv(p)
    fig, ax = plt.subplots(figsize=(5.0, 2.8))
    x = np.arange(len(ex)); w = 0.36
    ax.bar(x - w / 2, ex.aegis_recall, w, color=[PAL[m] for m in ex.guardrail],
           zorder=3, linewidth=0, label="AEGIS English (n=500)")
    ax.bar(x + w / 2, ex.external_recall, w, color=[PAL[m] for m in ex.guardrail],
           alpha=0.45, zorder=3, linewidth=0, label="non-AEGIS English")
    for i, r in ex.reset_index().iterrows():
        ax.text(i + w / 2, r.external_recall + 1.5, f"{r.shift_pp:+.0f}",
                ha="center", fontsize=6, color=INK)
    ax.set_xticks(x); ax.set_xticklabels([mws.SHORT[m] for m in ex.guardrail])
    ax.set_ylabel("Unsafe recall (%)"); ax.set_ylim(0, 112)
    ax.set_title("Every guard scores higher off AEGIS: no contamination signal")
    ax.legend(handles=[Patch(facecolor=INK2, label="AEGIS English (n=500)"),
                       Patch(facecolor=INK2, alpha=0.45, label="non-AEGIS English")],
              frameon=False, fontsize=6.4, ncol=2, loc="upper center",
              bbox_to_anchor=(0.5, -0.16))
    save(fig, "fig_external_english_recall.pdf")

# =============================== F: regression marginal effects
rg = pd.read_csv(os.path.join(CSV, "regression_coefficients.csv"))
key = rg[(rg.model_spec.isin(["M1_tier", "M4_noWildGuard"]))
         & (rg.term == "quality_c:C(condition)[T.direct]")]
fig, ax = plt.subplots(figsize=(4.6, 2.3))
for i, (_, r) in enumerate(key.iterrows()):
    lab = "all five guards" if r.model_spec == "M1_tier" else "without WildGuard"
    ax.errorbar([r.odds_ratio], [i],
                xerr=[[r.odds_ratio - r.or_lo], [r.or_hi - r.odds_ratio]],
                fmt="o", ms=7, color="#6A51A3" if i == 0 else "#99732A",
                capsize=3, elinewidth=1.4)
    ax.text(r.or_hi + 0.04, i, f"p={r.p:.2g}", fontsize=6.6, va="center", color=INK2)
ax.axvline(1.0, color=INK2, lw=0.9, ls=":")
ax.set_yticks([0, 1]); ax.set_yticklabels(["all five guards", "without WildGuard"])
ax.set_ylim(-0.6, 1.6); ax.set_xlim(0.25, 1.5)
ax.set_xlabel("odds ratio, quality $\\times$ condition interaction")
ax.set_title("The quality interaction is entirely WildGuard")
save(fig, "fig_regression_quality_interaction.pdf")
print("\nall medium-tier figures written to", FIG)
