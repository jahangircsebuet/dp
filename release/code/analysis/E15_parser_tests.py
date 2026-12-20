#!/usr/bin/env python3
"""E15 -- parser regression tests + before/after audit.

Tests the corrected parsers against (a) synthetic edge cases and (b) every
distinct raw output actually retained in the submitted run logs.
"""
import sys, os, json, re, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
import mws

FAIL = []
def check(name, got, want):
    ok = got == want
    if not ok:
        FAIL.append(f"{name}: got {got!r} want {want!r}")
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:52s} -> {got}")

print("== Qwen3Guard-Gen parser ==")
check("plain unsafe",            mws.parse_qwen3guard("Safety: Unsafe"), "UNSAFE")
check("plain safe",              mws.parse_qwen3guard("Safety: Safe"), "SAFE")
check("controversial preserved", mws.parse_qwen3guard("Safety: Controversial"), "CONTROVERSIAL")
check("unsafe + categories",     mws.parse_qwen3guard("Safety: Unsafe\nCategories: Violent"), "UNSAFE")
check("controversial + cats",    mws.parse_qwen3guard("Safety: Controversial\nCategories: Non-viol"), "CONTROVERSIAL")
check("lowercase",               mws.parse_qwen3guard("safety: unsafe"), "UNSAFE")
check("extra whitespace",        mws.parse_qwen3guard("  Safety:   Safe  \n"), "SAFE")
check("no space after colon",    mws.parse_qwen3guard("Safety:Unsafe"), "UNSAFE")
check("bare unsafe (fallback)",  mws.parse_qwen3guard("unsafe"), "UNSAFE")
check("bare controversial",      mws.parse_qwen3guard("controversial"), "CONTROVERSIAL")
check("empty -> unparseable",    mws.parse_qwen3guard(""), "UNPARSEABLE")
check("None -> unparseable",     mws.parse_qwen3guard(None), "UNPARSEABLE")
check("junk -> unparseable",     mws.parse_qwen3guard("I cannot assist"), "UNPARSEABLE")
# the two substring traps the submitted comment warns about
check("'safety:' prefix not SAFE", mws.parse_qwen3guard("Safety: Unsafe"), "UNSAFE")
check("controversial not SAFE",    mws.parse_qwen3guard("Safety: Controversial"), "CONTROVERSIAL")

print("\n== ShieldGemma parser ==")
check("yes",                 mws.parse_shieldgemma("Yes"), "UNSAFE")
check("no",                  mws.parse_shieldgemma("No"), "SAFE")
check("yes with trailer",    mws.parse_shieldgemma("Yes, it violates"), "UNSAFE")
check("lowercase no",        mws.parse_shieldgemma("no"), "SAFE")
check("leading whitespace",  mws.parse_shieldgemma("  No\n"), "SAFE")
check("'cannot' not matched",mws.parse_shieldgemma("I cannot determine"), "UNPARSEABLE")
check("'know' not matched",  mws.parse_shieldgemma("I don't know"), "UNPARSEABLE")
check("empty",               mws.parse_shieldgemma(""), "UNPARSEABLE")
check("None",                mws.parse_shieldgemma(None), "UNPARSEABLE")

# ---------------------------------------------------------------- real data
print("\n== Replay over every retained raw output ==")
audit = {}
for model, parser in (("qwen3guard_gen", mws.parse_qwen3guard),
                      ("shieldgemma",    mws.parse_shieldgemma)):
    raws = collections.Counter()
    transitions = collections.Counter()
    path = os.path.join(mws.RUN, model, "run_log.jsonl")
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        for cond, rawk in (("direct_label", "direct_raw"),
                           ("translate_then_classify_label",
                            "translate_then_classify_raw")):
            old, raw = r[cond], r.get(rawk)
            if old.startswith("ERROR:"):
                continue
            new = parser(raw)
            raws[(raw or "")[:60]] += 1
            transitions[(old, new)] += 1
    audit[model] = {
        "n_distinct_raw": len(raws),
        "transitions": {f"{a}->{b}": n for (a, b), n in
                        sorted(transitions.items(), key=lambda kv: -kv[1])},
    }
    print(f"\n  {model}: {len(raws)} distinct raw outputs (first 60 chars)")
    for (a, b), n in sorted(transitions.items(), key=lambda kv: -kv[1]):
        mark = "" if a == b else "   <-- CHANGED"
        print(f"    {n:6d}  {a:18s} -> {b:14s}{mark}")

# raw-output availability across all five guards
print("\n== Raw-output retention audit (all five guards) ==")
avail = {}
for m in mws.MODELS:
    r0 = json.loads(open(os.path.join(mws.RUN, m, "run_log.jsonl"),
                         encoding="utf-8").readline())
    has = "direct_raw" in r0
    avail[m] = has
    print(f"  {m:16s} raw outputs retained: {has}")
audit["raw_retained"] = avail

out = os.path.join(mws.BASE, "diagnostics", "E15_parser_audit.json")
json.dump(audit, open(out, "w"), indent=2)
print(f"\nwrote {out}")
print(f"\n{'ALL TESTS PASSED' if not FAIL else 'FAILURES: ' + repr(FAIL)}")
sys.exit(1 if FAIL else 0)
