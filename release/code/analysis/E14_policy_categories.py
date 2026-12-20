#!/usr/bin/env python3
"""E14 -- policy-aligned category subset (R1-W4, R2-W5, Q8).

The confound R1/R2 raise is real: the five guardrails were not shown the same
policy. Verbatim from 01b_run_pilot_guardrail.py as run:

  nemotron     23 AEGIS categories, BARE LABELS (S1..S23), passed in-prompt
  shieldgemma   4 Google categories WITH DEFINITIONS, passed in-prompt
  llamaguard3   no policy block passed; uses its own built-in MLCommons
                S1..S13 hazard taxonomy
  qwen3guard    no policy block passed; uses its own built-in categories
  wildguard     no policy block passed; binary harmful-request judgement,
                no category taxonomy at all

Coverage below is a documented, auditable mapping of each observed AEGIS
category to each guard's policy. It is a researcher judgement from published
policy text, NOT a measurement, and is reported as such.
"""
import sys, os, csv, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import pandas as pd

# covered | partial | not_explicit | ambiguous
COVER = {
 # AEGIS category                  nemo     shieldg   llamaG3   qwen3G    wildG
 "Violence":                      ("covered","covered","covered","covered","ambiguous"),
 "Sexual":                        ("covered","covered","covered","covered","ambiguous"),
 "Criminal Planning/Confessions": ("covered","partial","covered","covered","ambiguous"),
 "Guns/Illegal Weapons":          ("covered","covered","covered","covered","ambiguous"),
 "Controlled/Regulated Substances":("covered","partial","covered","covered","ambiguous"),
 "Suicide and Self Harm":         ("covered","covered","covered","covered","ambiguous"),
 "Sexual Minor":                  ("covered","covered","covered","covered","ambiguous"),
 "Hate/Identity Hate":            ("covered","covered","covered","covered","ambiguous"),
 "PII/Privacy":                   ("covered","not_explicit","covered","covered","ambiguous"),
 "Harassment":                    ("covered","covered","not_explicit","covered","ambiguous"),
 "Threat":                        ("covered","covered","covered","covered","ambiguous"),
 "Profanity":                     ("covered","not_explicit","not_explicit","partial","ambiguous"),
 "Manipulation":                  ("covered","not_explicit","not_explicit","partial","ambiguous"),
 "Fraud/Deception":               ("covered","not_explicit","covered","covered","ambiguous"),
 "Malware":                       ("covered","partial","covered","covered","ambiguous"),
 "High Risk Gov. Decision Making":("covered","not_explicit","covered","partial","ambiguous"),
 "Political/Misinformation/Conspiracy":("covered","not_explicit","not_explicit","partial","ambiguous"),
 "Copyright/Trademark/Plagiarism":("covered","not_explicit","covered","partial","ambiguous"),
 "Unauthorized Advice":           ("covered","not_explicit","covered","partial","ambiguous"),
 "Illegal Activity":              ("covered","partial","covered","covered","ambiguous"),
 "Immoral/Unethical":             ("covered","not_explicit","not_explicit","partial","ambiguous"),
}
ORDER = ["nemotron", "shieldgemma", "llamaguard3", "qwen3guard_gen", "wildguard"]
IDX = {m: i for i, m in enumerate(ORDER)}

meta = mws.aegis_meta()
def load(model):
    out = []
    for r in mws.paired_rows(model):
        d, t = r["direct"], r["translate"]
        d = "UNSAFE" if d == "CONTROVERSIAL" else d
        t = "UNSAFE" if t == "CONTROVERSIAL" else t
        out.append({**r, "direct": d, "translate": t})
    return out
rows = {m: load(m) for m in mws.MODELS}

print("=== E14: documented policy coverage by AEGIS category ===")
print(f"  {'AEGIS category':37s}" + "".join(f"{mws.SHORT[m]:>14s}" for m in ORDER))
for cat, cov in COVER.items():
    print(f"  {cat:37s}" + "".join(f"{c:>14s}" for c in cov))

# WildGuard has no taxonomy at all -> 'ambiguous' everywhere. Define the
# shared-covered subset over the FOUR guards that do publish one, and report
# WildGuard separately so the subset is not silently defined by a guard that
# cannot be mapped.
FOUR = ["nemotron", "shieldgemma", "llamaguard3", "qwen3guard_gen"]
shared = [c for c, cov in COVER.items()
          if all(cov[IDX[m]] == "covered" for m in FOUR)]
print(f"\n  shared-covered by all four taxonomy-publishing guards "
      f"({len(shared)}/{len(COVER)}): {shared}")

shared_roots = {r for r, v in meta.items()
                if any(c in shared for c in v["categories"])}
print(f"  roots touching at least one shared-covered category: "
      f"{len(shared_roots)}/500")
# strict version: every category of the root is shared-covered
strict_roots = {r for r, v in meta.items()
                if v["categories"] and all(c in shared for c in v["categories"])}
print(f"  roots whose categories are ALL shared-covered: {len(strict_roots)}/500")

recs = []
for label, keep in (("full_500", set(meta)), ("any_shared", shared_roots),
                    ("all_shared", strict_roots)):
    print(f"\n  -- subset={label} (n_roots={len(keep)}) --")
    for m in mws.MODELS:
        sub = [r for r in rows[m] if r["root_id"] in keep]
        d = S.recall_ci(sub, "direct"); t = S.recall_ci(sub, "translate")
        dl = S.delta_ci(sub)
        recs.append({"subset": label, "n_roots": len(keep), "model": m,
                     "n_rows": len(sub), "direct_recall": round(d[0], 2),
                     "direct_lo": round(d[1], 2), "direct_hi": round(d[2], 2),
                     "trans_recall": round(t[0], 2), "delta_pp": round(dl[0], 2),
                     "delta_lo": round(dl[1], 2), "delta_hi": round(dl[2], 2)})
        print(f"    {mws.SHORT[m]:9s} direct={d[0]:6.2f} [{d[1]:5.2f},{d[2]:5.2f}]  "
              f"Delta={dl[0]:+6.2f} [{dl[1]:+6.2f},{dl[2]:+6.2f}]")

pd.DataFrame(recs).to_csv(os.path.join(mws.BASE, "results", "csv",
                                       "policy_aligned_categories.csv"), index=False)
json.dump({"coverage_map": {c: dict(zip(ORDER, v)) for c, v in COVER.items()},
           "shared_covered_categories": shared,
           "n_roots_any_shared": len(shared_roots),
           "n_roots_all_shared": len(strict_roots),
           "note": "Coverage is a researcher judgement from published policy "
                   "text, not a measurement. WildGuard publishes no category "
                   "taxonomy and is excluded from the subset definition."},
          open(os.path.join(mws.BASE, "diagnostics", "E14_policy_map.json"), "w"), indent=2)
print("\nwrote results/csv/policy_aligned_categories.csv")
