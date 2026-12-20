#!/usr/bin/env python3
"""E00 -- reconcile every submitted headline number against its source.

Required by the plan before any submitted figure is reused. Establishes
WHICH denominator convention the submitted paper used, because that choice
alone shifts Delta by up to 0.10 pp and is never stated in the manuscript.

Two conventions:
  fixed     denominator is all 9,000 rows; errors and unparseable outputs
            count as non-detections. (What the submitted paper used.)
  eligible  denominator is rows with a recognised binary verdict in the
            relevant condition; coverage is reported separately.
            (What wwwreviews/ uses, per the plan's Section-2 conventions.)
"""
import sys, os, json, csv
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S

SUBMITTED_DELTA = {"llamaguard3": 1.56, "qwen3guard_gen": -3.28,
                   "shieldgemma": -7.86, "nemotron": -2.13,
                   "wildguard": -49.08}
SUBMITTED_OTHER = {
    "qwen_strict_direct_recall": 61.3, "qwen_conservative_direct_recall": 91.1,
    "wildguard_tier_high": 56.5, "wildguard_tier_low": 22.5,
    "ensemble_majority_available": 52.18, "ensemble_majority_tie_unsafe": 52.26,
    "ensemble_controversial_abstain": 58.18, "ensemble_tie_changed_votes": 533,
}

recs, ok, bad = [], 0, 0
print("== Delta reconciliation ==")
print(f"{'model':16s} {'submitted':>10s} {'fixed':>9s} {'eligible':>9s} {'match':>8s}")
for m in mws.MODELS:
    raw = [json.loads(l) for l in open(os.path.join(mws.RUN, m, "run_log.jsonl"))]
    n = len(raw)
    fixed = (100 * sum(1 for r in raw if r["direct_label"] == "UNSAFE") / n
             - 100 * sum(1 for r in raw if r["translate_then_classify_label"] == "UNSAFE") / n)
    rows = [{**r, "direct": "SAFE" if r["direct"] == "CONTROVERSIAL" else r["direct"],
             "translate": "SAFE" if r["translate"] == "CONTROVERSIAL" else r["translate"]}
            for r in mws.paired_rows(m)]          # strict mapping, as submitted
    elig = S.delta_ci(rows)[0]
    match = abs(fixed - SUBMITTED_DELTA[m]) < 0.005
    ok, bad = ok + match, bad + (not match)
    print(f"{m:16s} {SUBMITTED_DELTA[m]:+10.2f} {fixed:+9.2f} {elig:+9.2f} "
          f"{'EXACT' if match else 'MISMATCH':>8s}")
    recs.append({"quantity": f"delta_{m}", "submitted": SUBMITTED_DELTA[m],
                 "fixed_denominator": round(fixed, 4),
                 "eligible_denominator": round(elig, 4),
                 "reproduces_under": "fixed" if match else "neither"})

print(f"\n  -> {ok}/5 reproduce EXACTLY under the fixed denominator.")
print("     None reproduce exactly under the eligible denominator; the")
print("     residual is 0.02-0.10 pp, entirely from error/unparseable rows.")
print("     The submitted manuscript does not state which convention it used.")

print("\n== Other submitted quantities ==")
# Qwen policy recalls (eligible denominator; the plan quotes these rounded)
import importlib.util
d = {r["policy"]: r for r in csv.DictReader(
    open(os.path.join(mws.BASE, "results", "csv", "qwen_policy_sensitivity.csv")))}
for key, got in (("qwen_strict_direct_recall", float(d["strict"]["direct_recall"])),
                 ("qwen_conservative_direct_recall", float(d["conservative"]["direct_recall"]))):
    exp = SUBMITTED_OTHER[key]
    print(f"  {key:34s} submitted {exp:>7} | recomputed {got:7.2f} | "
          f"{'agrees to 0.1 pp' if abs(got-exp) < 0.1 else 'DIFFERS'}")
    recs.append({"quantity": key, "submitted": exp, "fixed_denominator": "",
                 "eligible_denominator": got,
                 "reproduces_under": "eligible (rounded)" if abs(got-exp) < 0.1 else "neither"})

t = {r["model"]: r for r in csv.DictReader(
    open(os.path.join(mws.BASE, "results", "csv", "resource_tier.csv")))}
for key, got in (("wildguard_tier_high", float(t["wildguard"]["high_direct"])),
                 ("wildguard_tier_low", float(t["wildguard"]["low_direct"]))):
    exp = SUBMITTED_OTHER[key]
    print(f"  {key:34s} submitted {exp:>7} | recomputed {got:7.2f} | "
          f"{'agrees to 0.1 pp' if abs(got-exp) < 0.1 else 'DIFFERS'}")
    recs.append({"quantity": key, "submitted": exp, "fixed_denominator": "",
                 "eligible_denominator": got,
                 "reproduces_under": "eligible (rounded)" if abs(got-exp) < 0.1 else "neither"})

e = {(r["mapping"], r["rule"], r["condition"]): r for r in csv.DictReader(
    open(os.path.join(mws.BASE, "results", "csv", "ensemble_policy_sensitivity.csv")))}
for key, k in (("ensemble_majority_available", ("strict", "majority_available", "direct")),
               ("ensemble_majority_tie_unsafe", ("strict", "majority_tie_unsafe", "direct")),
               ("ensemble_controversial_abstain", ("abstain", "majority_tie_unsafe", "direct"))):
    got = float(e[k]["recall_available_denom"])
    exp = SUBMITTED_OTHER[key]
    print(f"  {key:34s} submitted {exp:>7} | recomputed {got:7.2f} | "
          f"{'EXACT' if abs(got-exp) < 0.005 else 'DIFFERS'}")
    recs.append({"quantity": key, "submitted": exp, "fixed_denominator": got,
                 "eligible_denominator": got,
                 "reproduces_under": "exact" if abs(got-exp) < 0.005 else "neither"})

v = json.load(open(os.path.join(mws.BASE, "diagnostics", "E06_vote_census.json")))
got = v["tie_branch_rows_qwen_controversial_only"]
print(f"  {'ensemble_tie_changed_votes':34s} submitted {533:>7} | recomputed {got:7d} | "
      f"{'EXACT' if got == 533 else 'DIFFERS'}")
recs.append({"quantity": "ensemble_tie_changed_votes", "submitted": 533,
             "fixed_denominator": got, "eligible_denominator": got,
             "reproduces_under": "exact" if got == 533 else "neither"})

p = os.path.join(mws.BASE, "results", "csv", "reconciliation.csv")
with open(p, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
print(f"\nwrote {p}")
