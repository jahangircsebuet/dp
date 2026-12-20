"""Integrity check on writeup/multiwebsafe.tex: braces, math delimiters,
environment nesting, \\cite<->refs.bib (no dangling, no unused), \\label<->\\ref
(no dangling, no unreferenced), and the existence of every \\includegraphics
target. Exits non-zero on any failure.
"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "writeup", "multiwebsafe.tex")
BIB = os.path.join(HERE, "writeup", "refs.bib")

s = open(TEX, encoding="utf-8").read()
bib = open(BIB, encoding="utf-8").read()
ok = True


def bad(m):
    global ok
    ok = False
    print("FAIL: " + m)


t = re.sub(r"\\[{}$%&_#]", "", s)
t = re.sub(r"(?<!\\)%.*", "", t)
delta = t.count("{") - t.count("}")
print("braces: %d open, %d close, delta %d" % (t.count("{"), t.count("}"), delta))
if delta:
    bad("unbalanced braces")
nd = t.count("$")
print("inline math $: %d (%s)" % (nd, "even" if nd % 2 == 0 else "ODD"))
if nd % 2:
    bad("odd number of $")

stack = []
for m in re.finditer(r"\\(begin|end)\{([^}]+)\}", s):
    if m.group(1) == "begin":
        stack.append((m.group(2), m.start()))
    elif not stack or stack[-1][0] != m.group(2):
        bad("environment mismatch at char %d: \\end{%s}" % (m.start(), m.group(2)))
        if stack:
            stack.pop()
    else:
        stack.pop()
if stack:
    bad("unclosed environments: %s" % [e[0] for e in stack])
print("environments: balanced" if not stack else "environments: UNBALANCED")

keys = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)", bib))
cited = set()
for m in re.findall(r"\\cite[a-zA-Z]*\s*(?:\[[^\]]*\])*\s*\{([^}]*)\}", s):
    cited |= {k.strip() for k in m.split(",") if k.strip()}
print("bib entries %d, distinct cite keys %d" % (len(keys), len(cited)))
if cited - keys:
    bad("\\cite keys with no refs.bib entry: %s" % sorted(cited - keys))
if keys - cited:
    bad("refs.bib entries never cited: %s" % sorted(keys - cited))

labels = re.findall(r"\\label\{([^}]+)\}", s)
dups = [k for k, v in collections.Counter(labels).items() if v > 1]
if dups:
    bad("duplicate labels: %s" % dups)
refs = set()
for m in re.findall(r"\\(?:ref|autoref|eqref|Cref|cref)\{([^}]*)\}", s):
    refs |= {k.strip() for k in m.split(",") if k.strip()}
L = set(labels)
print("labels %d, distinct refs %d" % (len(L), len(refs)))
if refs - L:
    bad("\\ref with no matching \\label: %s" % sorted(refs - L))
if L - refs:
    bad("\\label never referenced: %s" % sorted(L - refs))

gs = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", s)
missing = [g for g in gs
           if not os.path.exists(os.path.normpath(os.path.join(HERE, "writeup", g)))]
print("includegraphics %d, missing %d" % (len(gs), len(missing)))
for g in missing:
    bad("missing figure file: %s" % g)

ntab = s.count("\\begin{table}") + s.count("\\begin{table*}")
nfig = s.count("\\begin{figure}") + s.count("\\begin{figure*}")
print("table environments: %d" % ntab)
print("figure environments: %d" % nfig)
for env in ("table", "figure"):
    for star in ("", "*"):
        b = s.count("\\begin{%s%s}" % (env, star))
        e = s.count("\\end{%s%s}" % (env, star))
        if b != e:
            bad("%s%s begin/end mismatch: %d/%d" % (env, star, b, e))

print("\nRESULT: " + ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
