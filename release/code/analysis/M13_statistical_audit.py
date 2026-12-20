#!/usr/bin/env python3
"""M13 -- comprehensive statistical audit.

Four parts:
  A  unit tests of the estimators against closed-form answers on toy data
  B  join integrity and denominator accounting on the real data
  C  row-level vs root-clustered intervals -- what the submitted
     bootstrap_ci() understates, quantified
  D  declared multiple-comparison families
"""
import sys, os, json, csv, importlib.util
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws, mwstats as S
import numpy as np

FAIL = []
def check(name, got, want, tol=1e-9):
    ok = abs(got - want) <= tol if isinstance(want, float) else got == want
    if not ok: FAIL.append(f"{name}: got {got!r} want {want!r}")
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:56s} {got}")

print("=" * 80)
print("A -- estimator unit tests on toy data with known answers")
print("=" * 80)
# 4 roots x 5 rows; root i has i detections out of 5 -> total 0+1+2+3=6 of 20
toy = [{"root_id": f"r{i}", "direct": "UNSAFE" if j < i else "SAFE",
        "translate": "UNSAFE" if j < 2 else "SAFE"}
       for i in range(4) for j in range(5)]
check("recall = 6/20", S.recall(toy, "direct"), 30.0)
check("recall_ci point matches recall", S.recall_ci(toy, "direct")[0], 30.0)
check("recall_ci n_items", S.recall_ci(toy, "direct")[3], 20)
check("recall_ci n_clusters", S.recall_ci(toy, "direct")[4], 4)
# translate: 2 of 5 per root -> 8/20 = 40%
check("translate recall = 8/20", S.recall(toy, "translate"), 40.0)
check("delta = 30 - 40", S.delta_ci(toy)[0], -10.0)
# flip rate: rows where direct != translate
nflip = sum(1 for t in toy if t["direct"] != t["translate"])
check("flip rate matches manual count", S.flip_ci(toy)[0], 100.0 * nflip / 20)
# all-same data -> zero-width interval
same = [{"root_id": f"r{i}", "direct": "UNSAFE"} for i in range(50)]
ci = S.recall_ci(same, "direct")
check("degenerate data gives zero-width CI", ci[1] == ci[2] == 100.0, True)
# errors must be excluded from the denominator, not counted as misses
err = [{"root_id": "r0", "direct": "UNSAFE"}, {"root_id": "r0", "direct": "ERROR:X"}]
check("errors excluded from eligible denominator", S.recall(err, "direct"), 100.0)
# seed determinism
a = S.recall_ci(toy, "direct"); b = S.recall_ci(toy, "direct")
check("same seed -> identical interval", a == b, True)
# Holm
check("holm monotone and capped", S.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
check("holm caps at 1.0", S.holm([0.9, 0.95])[1], 1.0)
# McNemar on a known 2x2
mc = [{"root_id": f"r{i}", "a": "UNSAFE", "b": "SAFE"} for i in range(10)]
n01, n10, p = S.mcnemar_paired(mc, "a", "b")
check("mcnemar discordant counts (10 vs 0)", (n10, n01), (10, 0))
check("mcnemar p for 10/0", round(p, 6), round(2 * 0.5 ** 10, 6))

print("\n" + "=" * 80)
print("B -- join integrity and denominator accounting (real data)")
print("=" * 80)
roots = set(mws.roots())
for m in mws.MODELS:
    rows = mws.paired_rows(m)
    keys = {(r["root_id"], r["language"]) for r in rows}
    eng = mws.english_rows(m)
    dup = len(rows) - len(keys)
    missing = {(r, l) for r in roots for l in mws.LANGS} - keys
    print(f"  {m:16s} rows={len(rows):5d} unique_keys={len(keys):5d} dup={dup} "
          f"missing={len(missing)} english_roots={len(eng)} "
          f"english_join={len(set(eng) & roots)}/{len(roots)}")
    if dup or missing or len(set(eng) & roots) != 500:
        FAIL.append(f"join integrity {m}")
meta = mws.aegis_meta()
print(f"  AEGIS metadata join: {len(set(meta) & roots)}/{len(roots)} roots")
if len(set(meta) & roots) != 500: FAIL.append("aegis join")

print("\n" + "=" * 80)
print("C -- row-level vs root-clustered intervals")
print("=" * 80)
print("""  The submitted pipeline uses llm_client.bootstrap_ci(), which resamples
  individual ROWS:
        rng.choice(arr, size=(n_boot, n), replace=True).mean(axis=1)
  Each root contributes 18 correlated language variants, so row resampling
  treats 9,000 correlated observations as 9,000 independent ones. The
  resulting intervals are too narrow. Quantified below.
""")
print(f"  {'guardrail':16s} {'point':>7s} {'row-level 95% CI':>24s} {'clustered 95% CI':>24s} {'width x':>8s}")
rows_out = []
rng = np.random.default_rng(S.SEED)
for m in mws.MODELS:
    rows = [{**r, "direct": "SAFE" if r["direct"] == "CONTROVERSIAL" else r["direct"]}
            for r in mws.paired_rows(m)]
    el = [r for r in rows if r["direct"] in S.BIN]
    arr = np.array([1.0 if r["direct"] == "UNSAFE" else 0.0 for r in el])
    boot = rng.choice(arr, size=(2000, len(arr)), replace=True).mean(axis=1) * 100
    rlo, rhi = np.percentile(boot, [2.5, 97.5])
    c = S.recall_ci(rows, "direct")
    rw, cw = rhi - rlo, c[2] - c[1]
    print(f"  {mws.DISPLAY[m]:16s} {c[0]:7.2f} "
          f"[{rlo:8.2f},{rhi:8.2f}] [{c[1]:8.2f},{c[2]:8.2f}] {cw/rw:8.2f}")
    rows_out.append({"guardrail": m, "point": round(c[0], 2),
                     "row_lo": round(float(rlo), 2), "row_hi": round(float(rhi), 2),
                     "row_width": round(float(rw), 2),
                     "clustered_lo": round(c[1], 2), "clustered_hi": round(c[2], 2),
                     "clustered_width": round(cw, 2),
                     "width_ratio": round(cw / rw, 3)})
ratio = np.mean([r["width_ratio"] for r in rows_out])
print(f"\n  Root-clustered intervals are on average {ratio:.1f}x WIDER than")
print(f"  row-level ones. Any significance claim resting on a row-level")
print(f"  interval in the submitted paper must be rechecked.")

print("\n" + "=" * 80)
print("D -- declared multiple-comparison families")
print("=" * 80)
FAMILIES = {
 "F1 per-guard translation effect": {"k": 5, "test": "McNemar on root-collapsed discordance",
    "correction": "Holm", "where": "E04/E07 Delta per guardrail"},
 "F2 taxonomy factorial contrasts": {"k": 5, "test": "McNemar exact binomial",
    "correction": "Holm", "where": "M06 (applied: see taxonomy_factorial.csv)"},
 "F3 quality-quartile contrasts": {"k": 20, "test": "clustered bootstrap CI",
    "correction": "intervals reported, no p-values claimed", "where": "E02/E03"},
 "F4 regression coefficients": {"k": 12, "test": "cluster-robust Wald",
    "correction": "none applied; coefficients are exploratory", "where": "M10"},
 "F5 language-level correlations": {"k": 5, "test": "Spearman across 18 languages",
    "correction": "none needed; all null", "where": "E11"},
}
for k, v in FAMILIES.items():
    print(f"  {k:36s} k={v['k']:2d}  {v['test']:38s} -> {v['correction']}")
print("""
  Families are declared here so a reader can see what was and was not
  corrected. F3 reports intervals rather than p-values, and F4 is
  explicitly exploratory -- neither is corrected, and neither is used to
  support a significance claim.""")

out = os.path.join(mws.BASE, "results", "csv", "ci_method_comparison.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows_out[0])); w.writeheader(); w.writerows(rows_out)
json.dump({"families": FAMILIES, "mean_width_ratio_clustered_over_row": round(float(ratio), 3),
           "unit_tests_passed": not FAIL, "failures": FAIL},
          open(os.path.join(mws.BASE, "diagnostics", "M13_audit.json"), "w"), indent=2)
print(f"\nwrote {out}")
print(f"\n{'ALL AUDIT CHECKS PASSED' if not FAIL else 'FAILURES: ' + repr(FAIL)}")
sys.exit(1 if FAIL else 0)
