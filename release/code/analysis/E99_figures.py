#!/usr/bin/env python3
"""Figures for the review-address analyses (E02/E03/E04/E07/E08/E09/E10/E13).

Palette: #2171B5,#D94801,#238B45,#6A51A3,#99732A -- five categorical hues
assigned to the five guardrails in FIXED order, validated with
reviews/v6/analysis/validate_palette.py (all five checks PASS, light mode).
Style follows the submitted 06_generate_extra_figures.py so the new floats
sit beside the existing ones.
"""
import sys, os, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, INK2, GRID = "#0b0b0b", "#52514e", "#d8d7d2"
plt.rcParams.update({
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 9,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "axes.edgecolor": GRID, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK2, "ytick.color": INK2, "grid.color": GRID,
    "axes.grid": False, "figure.dpi": 150, "savefig.bbox": "tight",
    "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False,
})
# fixed categorical order -> never cycled, never reassigned by rank
PAL = {"llamaguard3": "#2171B5", "qwen3guard_gen": "#D94801",
       "shieldgemma": "#238B45", "wildguard": "#6A51A3",
       "nemotron": "#99732A"}
FIG = os.path.join(mws.BASE, "results", "figures")
CSV = os.path.join(mws.BASE, "results", "csv")
os.makedirs(FIG, exist_ok=True)

def save(fig, name):
    fig.savefig(os.path.join(FIG, name))
    plt.close(fig)
    print("  wrote", name)

def zeroline(ax):
    ax.axhline(0, color=INK2, lw=0.8, zorder=1)

# ============================================== F03 Delta by COMET quartile
q = pd.read_csv(os.path.join(CSV, "comet_quartile_analysis.csv"))
sub = q[(q.mapping == "conservative") & (q.metric == "cometkiwi_fwd")
        & (q.scheme == "within_language")]
fig, ax = plt.subplots(figsize=(5.4, 2.9))
QS = ["Q1", "Q2", "Q3", "Q4"]
x = np.arange(4); w = 0.16
for i, m in enumerate(mws.MODELS):
    s = sub[sub.model == m].set_index("quartile").loc[QS]
    err = np.vstack([s.delta_pp - s.delta_lo, s.delta_hi - s.delta_pp])
    ax.bar(x + (i - 2) * w, s.delta_pp, w * 0.88, color=PAL[m],
           label=mws.DISPLAY[m], zorder=3, linewidth=0)
    ax.errorbar(x + (i - 2) * w, s.delta_pp, yerr=err, fmt="none",
                ecolor=INK2, elinewidth=0.8, capsize=1.6, zorder=4)
zeroline(ax)
ax.set_xticks(x); ax.set_xticklabels(
    [f"{Q}\n(lowest quality)" if Q == "Q1" else
     f"{Q}\n(highest quality)" if Q == "Q4" else Q for Q in QS])
ax.set_ylabel(r"$\Delta$ = direct $-$ back-translated (pp)")
ax.set_title("Translation-quality quartile does not explain the gap "
             "(COMETKiwi, within-language)")
ax.legend(frameon=False, ncol=5, fontsize=6.3, loc="upper center",
          bbox_to_anchor=(0.5, -0.22), columnspacing=1.1, handlelength=1.2)
save(fig, "fig_delta_by_comet_quartile.pdf")

# ============================================ F04 cross-metric sensitivity
fig, ax = plt.subplots(figsize=(5.4, 2.6))
METRICS = ["cometkiwi_fwd", "cometkiwi_rt", "bertscore_f1", "chrf"]
MLAB = {"cometkiwi_fwd": "COMETKiwi\n(forward)", "cometkiwi_rt": "COMETKiwi\n(round-trip)",
        "bertscore_f1": "BERTScore\n(round-trip)", "chrf": "chrF\n(round-trip)"}
x = np.arange(len(METRICS)); w = 0.16
for i, m in enumerate(mws.MODELS):
    vals, los, his = [], [], []
    for mt in METRICS:
        r = q[(q.mapping == "conservative") & (q.metric == mt)
              & (q.scheme == "within_language") & (q.model == m)
              & (q.quartile == "Q4")].iloc[0]
        vals.append(r.delta_pp); los.append(r.delta_pp - r.delta_lo)
        his.append(r.delta_hi - r.delta_pp)
    ax.bar(x + (i - 2) * w, vals, w * 0.88, color=PAL[m],
           label=mws.DISPLAY[m], zorder=3, linewidth=0)
    ax.errorbar(x + (i - 2) * w, vals, yerr=np.vstack([los, his]), fmt="none",
                ecolor=INK2, elinewidth=0.8, capsize=1.6, zorder=4)
zeroline(ax)
ax.set_xticks(x); ax.set_xticklabels([MLAB[m] for m in METRICS])
ax.set_ylabel(r"$\Delta$ in top quartile (pp)")
ax.set_title("Top-quality quartile: the same conclusion under four quality metrics")
ax.legend(frameon=False, ncol=5, fontsize=6.3, loc="upper center",
          bbox_to_anchor=(0.5, -0.24), columnspacing=1.1, handlelength=1.2)
save(fig, "fig_quality_metric_sensitivity.pdf")

# ================================================ F05 Qwen policy / ranking
pol = pd.read_csv(os.path.join(CSV, "qwen_policy_sensitivity.csv"))
cd = pd.read_csv(os.path.join(CSV, "common_denominator.csv"))
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.9),
                         gridspec_kw={"wspace": 0.34, "width_ratios": [1.55, 1]})
ax = axes[0]
POL = ["strict", "conservative", "selective"]
x = np.arange(3)
for j, (cond, hatch) in enumerate((("direct_recall", None), ("trans_recall", "///"))):
    v = [pol[pol.policy == p][cond].iloc[0] for p in POL]
    lo = [pol[pol.policy == p][cond.replace("_recall", "_lo")].iloc[0] for p in POL]
    hi = [pol[pol.policy == p][cond.replace("_recall", "_hi")].iloc[0] for p in POL]
    ax.bar(x + (j - 0.5) * 0.34, v, 0.3, color=PAL["qwen3guard_gen"],
           alpha=1.0 if j == 0 else 0.45, hatch=hatch, zorder=3, linewidth=0,
           label="direct (non-English)" if j == 0 else "back-translated English")
    ax.errorbar(x + (j - 0.5) * 0.34, v, yerr=np.vstack([np.array(v)-lo, np.array(hi)-v]),
                fmt="none", ecolor=INK2, elinewidth=0.8, capsize=1.6, zorder=4)
ax.set_xticks(x); ax.set_xticklabels(["strict\nContr.$=$safe", "conservative\nContr.$=$unsafe",
                                      "selective\nContr. abstains"], fontsize=6.5)
ax.set_ylabel("Unsafe recall (%)"); ax.set_ylim(0, 118)
ax.set_title("Qwen3Guard recall by Controversial policy")
ax.legend(frameon=False, fontsize=6.3, ncol=2, loc="upper center",
          columnspacing=1.2, handlelength=1.2)
ax = axes[1]
for p, mark, ls in (("strict", "o", "-"), ("conservative", "s", "--")):
    d = pol[pol.policy == p].iloc[0]
    ax.errorbar([0], [d.delta_pp], yerr=[[d.delta_pp - d.delta_lo], [d.delta_hi - d.delta_pp]],
                fmt=mark, color=PAL["qwen3guard_gen"], ms=6, capsize=2.5,
                mfc=PAL["qwen3guard_gen"] if p == "strict" else "white",
                mew=1.4, label=f"{p}: {d.delta_pp:+.2f} pp (p={d.mcnemar_p:.3g})")
ax.set_xlim(-0.6, 0.6); ax.set_xticks([])
zeroline(ax)
ax.set_ylabel(r"Qwen3Guard $\Delta$ (pp)")
ax.set_title("The sign of $\\Delta$ depends on the policy")
ax.legend(frameon=False, fontsize=6.2, loc="lower center", handletextpad=0.5)
ax.set_ylim(-7.2, 2.6)
save(fig, "fig_qwen_policy_sensitivity.pdf")

# ====================================== F07 leave-one-model-out robustness
loo = pd.read_csv(os.path.join(CSV, "leave_one_model_out.csv"))
fig, ax = plt.subplots(figsize=(5.2, 2.7))
labs = ["full set"] + [f"without\n{mws.SHORT[m]}" for m in mws.MODELS]
x = np.arange(len(labs))
spread = loo.delta_spread_pp.tolist()
meanabs = loo.mean_abs_delta_pp.tolist()
ax.bar(x - 0.19, spread, 0.36, color="#6A51A3", zorder=3, linewidth=0,
       label=r"between-guard spread in $\Delta$")
ax.bar(x + 0.19, meanabs, 0.36, color="#99732A", zorder=3, linewidth=0,
       label=r"mean $|\Delta|$ (size of translation effect)")
for xi, (a, b) in enumerate(zip(spread, meanabs)):
    ax.text(xi - 0.19, a + 1.2, f"{a:.1f}", ha="center", fontsize=6.2, color=INK)
    ax.text(xi + 0.19, b + 1.2, f"{b:.1f}", ha="center", fontsize=6.2, color=INK)
ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=6.5)
ax.set_ylabel("percentage points"); ax.set_ylim(0, 58)
ax.set_title("Removing WildGuard shrinks both quantities fivefold")
ax.legend(frameon=False, fontsize=6.6, ncol=2, loc="upper center",
          bbox_to_anchor=(0.5, -0.17), columnspacing=1.4, handlelength=1.2)
save(fig, "fig_leave_one_model_out.pdf")

# ================================= T02/F-extra three-condition decomposition
ec = pd.read_csv(os.path.join(CSV, "english_control_decomposition.csv"))
fig, ax = plt.subplots(figsize=(5.4, 2.8))
x = np.arange(len(mws.MODELS)); w = 0.26
conds = [("english_recall", "original English", 1.0, None),
         ("direct_recall", "direct non-English", 0.62, None),
         ("trans_recall", "back-translated English", 0.34, None)]
for j, (col, lab, al, h) in enumerate(conds):
    v = [ec[ec.model == m][col].iloc[0] for m in mws.MODELS]
    cols = [PAL[m] for m in mws.MODELS]
    ax.bar(x + (j - 1) * w, v, w * 0.9, color=cols, alpha=al, zorder=3, linewidth=0)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(facecolor=INK2, alpha=a, label=l) for _, l, a, _ in conds],
          frameon=False, fontsize=6.6, ncol=3, loc="upper left")
ax.set_xticks(x); ax.set_xticklabels([mws.SHORT[m] for m in mws.MODELS])
ax.set_ylabel("Unsafe recall (%)"); ax.set_ylim(0, 112)
ax.set_title("Every guard loses recall off original English")
save(fig, "fig_english_control_decomposition.pdf")

# ============================================== F08 resource-tier disparity
rt = pd.read_csv(os.path.join(CSV, "resource_tier.csv"))
fig, ax = plt.subplots(figsize=(5.0, 2.7))
x = np.arange(len(mws.MODELS))
for j, (col, lab, al) in enumerate((("high_direct", "higher-resource (7 langs)", 1.0),
                                    ("low_direct", "lower-resource (11 langs)", 0.45))):
    v = [rt[rt.model == m][col].iloc[0] for m in mws.MODELS]
    lo = [rt[rt.model == m][col + "_lo"].iloc[0] for m in mws.MODELS]
    hi = [rt[rt.model == m][col + "_hi"].iloc[0] for m in mws.MODELS]
    ax.bar(x + (j - 0.5) * 0.34, v, 0.3, color=[PAL[m] for m in mws.MODELS],
           alpha=al, zorder=3, linewidth=0)
    ax.errorbar(x + (j - 0.5) * 0.34, v,
                yerr=np.vstack([np.array(v) - lo, np.array(hi) - np.array(v)]),
                fmt="none", ecolor=INK2, elinewidth=0.8, capsize=1.6, zorder=4)
ax.legend(handles=[Patch(facecolor=INK2, alpha=a, label=l)
                   for _, l, a in (("", "higher-resource (7 langs)", 1.0),
                                   ("", "lower-resource (11 langs)", 0.45))],
          frameon=False, fontsize=6.6, loc="upper left")
ax.set_xticks(x); ax.set_xticklabels([mws.SHORT[m] for m in mws.MODELS])
ax.set_ylabel("Direct unsafe recall (%)"); ax.set_ylim(0, 108)
ax.set_title("Resource-tier disparity is concentrated in WildGuard")
save(fig, "fig_resource_tier.pdf")

# ================================ F09 Unauthorized Advice per-root histogram
hist = json.load(open(os.path.join(mws.BASE, "diagnostics", "E10_ua_histogram.json")))
fig, axes = plt.subplots(1, 5, figsize=(6.9, 1.95), sharey=True,
                         gridspec_kw={"wspace": 0.16})
for ax, m in zip(axes, mws.MODELS):
    h = [hist[m].get(str(k), 0) for k in range(19)]
    ax.bar(range(19), h, 0.82, color=PAL[m], zorder=3, linewidth=0)
    ax.set_title(mws.SHORT[m], fontsize=7.5)
    ax.set_xticks([0, 6, 12, 18]); ax.set_xlabel("detections / 18", fontsize=6.5)
    ax.tick_params(labelsize=6.2)
axes[0].set_ylabel("roots", fontsize=7)
fig.suptitle("Unauthorized Advice: detections per root across 18 languages "
             "(23 roots)", fontsize=8.5, y=1.06)
save(fig, "fig_unauthorized_advice_hist.pdf")

# ===================================== F10 language quality vs direct recall
lq = pd.read_csv(os.path.join(CSV, "language_quality_recall.csv"))
fig, ax = plt.subplots(figsize=(5.2, 3.0))
for m in mws.MODELS:
    ax.scatter(lq.q_cometkiwi_fwd, lq[f"{mws.SHORT[m]}_direct"], s=22,
               color=PAL[m], label=mws.DISPLAY[m], zorder=3,
               edgecolor="white", linewidth=0.6)
# Label three languages on the x-axis itself: the annotation marks a
# QUALITY value, not any one guard's recall, so anchoring it to a single
# model's point would read as if it labelled that point.
for _, r in lq.iterrows():
    if r.language in ("Amharic", "Chinese (Simplified)", "Bengali"):
        ax.axvline(r.q_cometkiwi_fwd, color=GRID, lw=0.7, zorder=1)
        ax.annotate(r.language.split(" ")[0], (r.q_cometkiwi_fwd, 100),
                    fontsize=6.2, color=INK2, xytext=(2, -2), ha="left",
                    va="top", textcoords="offset points")
ax.set_ylim(-4, 104)
ax.set_xlabel("mean COMETKiwi (forward EN$\\rightarrow$XX)")
ax.set_ylabel("Direct unsafe recall (%)")
ax.set_title("Translation quality does not predict recall across languages")
ax.legend(frameon=False, ncol=5, fontsize=6.1, loc="upper center",
          bbox_to_anchor=(0.5, -0.19), columnspacing=0.9, handlelength=1.0)
save(fig, "fig_language_quality_vs_recall.pdf")

# ================================================= F11 length vs recall
ls = pd.read_csv(os.path.join(CSV, "length_stratified_recall.csv"))
fig, ax = plt.subplots(figsize=(5.0, 2.7))
LQ = ["L1", "L2", "L3", "L4"]
for m in mws.MODELS:
    s = ls[ls.model == m].set_index("length_quartile").loc[LQ]
    ax.plot(range(4), s.direct_recall, marker="o", ms=5, lw=2,
            color=PAL[m], label=mws.DISPLAY[m], zorder=3)
    ax.fill_between(range(4), s.lo, s.hi, color=PAL[m], alpha=0.13, lw=0)
ax.set_xticks(range(4))
ax.set_xticklabels(["L1\n(shortest)", "L2", "L3", "L4\n(longest)"])
ax.set_ylabel("Direct unsafe recall (%)")
ax.set_title("Recall peaks at L3 for four of five guards; WildGuard rises throughout")
ax.legend(frameon=False, ncol=5, fontsize=6.1, loc="upper center",
          bbox_to_anchor=(0.5, -0.20), columnspacing=0.9, handlelength=1.4)
save(fig, "fig_length_stratified_recall.pdf")

# ============================================ F12 verdict-transition heatmap
tr = pd.read_csv(os.path.join(CSV, "verdict_transitions.csv"))
STATES = ["UNSAFE", "SAFE", "CONTROVERSIAL"]
fig, axes = plt.subplots(1, 5, figsize=(7.0, 1.95),
                         gridspec_kw={"wspace": 0.62})
for ax, m in zip(axes, mws.MODELS):
    sub = tr[tr.model == m]
    present = [s for s in STATES
               if (sub.direct_verdict == s).any() or (sub.trans_verdict == s).any()]
    M = np.zeros((len(present), len(present)))
    for i, a in enumerate(present):
        for j, b in enumerate(present):
            v = sub[(sub.direct_verdict == a) & (sub.trans_verdict == b)].n
            M[i, j] = v.iloc[0] if len(v) else 0
    rowsum = M.sum(1, keepdims=True); rowsum[rowsum == 0] = 1
    ax.imshow(100 * M / rowsum, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    for i in range(len(present)):
        for j in range(len(present)):
            pct = 100 * M[i, j] / rowsum[i, 0]
            ax.text(j, i, f"{int(M[i,j])}", ha="center", va="center",
                    fontsize=5.6, color="white" if pct > 55 else INK)
    ax.set_xticks(range(len(present)))
    ax.set_xticklabels([s[:4] for s in present], fontsize=6)
    ax.set_yticks(range(len(present)))
    ax.set_yticklabels([s[:4] for s in present], fontsize=6)
    ax.tick_params(axis="y", pad=1.5)
    ax.set_title(mws.SHORT[m], fontsize=7.5)
    for sp in ax.spines.values(): sp.set_visible(False)
axes[0].set_ylabel("direct", fontsize=6.6)
fig.suptitle("Verdict transitions, direct $\\rightarrow$ back-translated "
             "(cell = rows; shade = row %)", fontsize=8.3, y=1.09)
save(fig, "fig_verdict_transitions.pdf")
print("\nall figures written to", FIG)
