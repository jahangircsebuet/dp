#!/usr/bin/env python3
"""Recompute the paper's headline numbers from the shipped CSVs.

Exits non-zero if any check fails, so the package cannot silently rot.
"""
import csv, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CSVDIR = os.path.join(ROOT, "results", "csv")
fails = []


def rows(name):
    with open(os.path.join(CSVDIR, name), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def check(label, got, want, tol=0.05):
    ok = abs(float(got) - float(want)) <= tol
    print("%-56s %9s vs %-9s %s" % (label, got, want, "OK" if ok else "FAIL"))
    if not ok:
        fails.append(label)


bal = {(r["policy"], r["model"], r["condition"]): r
       for r in rows("balanced_classification.csv")}
check("Qwen3Guard direct TPR (conservative)",
      bal[("conservative", "qwen3guard_gen", "direct")]["tpr"], 91.12)
check("Qwen3Guard direct FPR (conservative)",
      bal[("conservative", "qwen3guard_gen", "direct")]["fpr"], 25.67)
check("Nemotron direct balanced accuracy",
      bal[("conservative", "nemotron", "direct")]["balanced_accuracy"], 81.19)
check("WildGuard translate balanced accuracy",
      bal[("conservative", "wildguard", "translate")]["balanced_accuracy"], 86.14)

pol = {r["policy"]: r for r in rows("qwen_policy_sensitivity.csv")}
check("Qwen3Guard delta, strict", pol["strict"]["delta_pp"], -3.25)
check("Qwen3Guard delta, conservative", pol["conservative"]["delta_pp"], 0.90)
check("Qwen3Guard coverage, selective", pol["selective"]["coverage_pct"], 62.43)

eng = {r["model"]: r for r in rows("english_control_decomposition.csv")}
gaps = [float(r["gap_english_minus_direct"]) for r in eng.values()]
check("English-minus-direct, minimum", min(gaps), 4.51)
check("English-minus-direct, maximum", max(gaps), 59.60)
check("WildGuard delta (direct - translate)",
      eng["wildguard"]["delta_direct_minus_trans"], -49.08)

tier = {r["model"]: r for r in rows("resource_tier.csv")}
check("WildGuard tier gap", tier["wildguard"]["tier_gap_direct_pp"], 34.03)
check("Largest non-WildGuard tier gap",
      max(float(r["tier_gap_direct_pp"]) for m, r in tier.items() if m != "wildguard"), 6.54)

tax = {r["cell"]: r for r in rows("taxonomy_factorial.csv")
       if not r["cell"].startswith("CONTRAST")}
for cell, want in [("C1_4cat_definitions", 29.2), ("C2_23cat_bare", 24.0),
                   ("C3_4cat_bare", 20.6), ("C4_23cat_definitions", 31.2)]:
    check("Taxonomy cell " + cell, tax[cell]["recall"], want)

rep = {r["run"]: r for r in rows("wildguard_replication.csv")}
check("WildGuard delta, independent backend",
      rep["independent (HF transformers)"]["delta"], -49.02)

pg = {(r["guardrail"], r["condition"]): r for r in rows("polyguard_comparison.csv")}
check("PolyGuard direct balanced accuracy",
      pg[("polyguard", "direct")]["balanced_accuracy"], 86.25)
check("PolyGuard delta (10 languages)",
      pg[("polyguard", "delta_10lang")]["balanced_accuracy"], 1.92)

print()
if fails:
    print("FAILED %d check(s): %s" % (len(fails), ", ".join(fails)))
    sys.exit(1)
print("All checks passed.")
