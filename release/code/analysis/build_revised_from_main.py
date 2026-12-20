#!/usr/bin/env python3
"""Build writeup/revised.tex from writeup/main.tex.

main.tex is the faithful LaTeX of the submitted PDF (4 RQs, 15 tables,
13 figures).  This script layers on ONLY the content that answers the four
reviews, so every section the author responses cite exists and is numbered
as cited:

  R1 zHwb  Q1 -> 6.4   Q2 -> 6.4   Q3 -> 6      Q4 -> 7     Q5 -> 6
           W1 -> title/6/6.4   W3 -> 6.1/6.2   W4 -> 6.3   W6 -> 6   W7 -> 7
  R2 XAuW  W1 -> 7     W2 -> 4.5/6.1   W3/Q1 -> 4.6/6.2
           W4/Q2 -> 6.4/7   W5/Q3 -> 4.4/6.3
  R3 2Uvj  W1 -> structure/floats/metadata   W2 -> 4.5/6.1/7
  R4 5ZwM  W1 -> 4.5/6.1   W2 -> title/6/6.4/7   W3 -> 6.4
           W4 -> 6.4   W5/W8 -> metadata   W6/W7/W9 -> 7 + statements

Idempotent: always re-reads main.tex, never its own output.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WRITEUP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "writeup")
SRC = os.path.join(WRITEUP, "main.tex")
DST = os.path.join(WRITEUP, "revised.tex")

FLOAT_BEGIN = re.compile(r"\\begin\{(table\*?|figure\*?)\}")


def find_floats(s):
    """Balanced-environment scan; regex backreferences span adjacent floats."""
    out = []
    for m in FLOAT_BEGIN.finditer(s):
        env = m.group(1)
        depth, pos = 1, m.end()
        b, e = r"\begin{%s}" % env, r"\end{%s}" % env
        while depth:
            nb, ne = s.find(b, pos), s.find(e, pos)
            if ne == -1:
                break
            if nb != -1 and nb < ne:
                depth, pos = depth + 1, nb + len(b)
            else:
                depth, pos = depth - 1, ne + len(e)
        else:
            out.append((m.start(), pos, s[m.start():pos]))
    return out


def drop_floats(s, labels):
    """Remove only floats whose OWN label is listed."""
    for start, end, body in sorted(find_floats(s), key=lambda t: -t[0]):
        own = re.findall(r"\\label\{([^}]+)\}", body)
        if own and all(l in labels for l in own):
            s = s[:start] + s[end:]
    return s


def sub1(s, old, new, what):
    if s.count(old) != 1:
        sys.exit("anchor %r matched %d times (expected 1)" % (what, s.count(old)))
    return s.replace(old, new, 1)


# ---------------------------------------------------------------- preamble
TYPESET_FIXES = r"""
%% --- revision: review-copy front matter -----------------------------------
%% printacmref=false drops the "ACM Reference Format" block, which is what
%% carried the publisher address "ACM, New York, NY, USA" and the placeholder
%% DOI. \setcopyright{none} with empty ISBN/price/DOI replaces the full
%% rights-and-permissions paragraph with the short venue line plus year:
%%     WWW '27, Dublin, Ireland
%%     2027.
%% Do NOT add \renewcommand\footnotetextcopyrightpermission[1]{}: that
%% suppresses this block entirely and leaves the footer blank.
%% At camera-ready, restore \setcopyright from the ACM rights email, put the
%% real \acmISBN/\acmDOI back, and set printacmref=true.
\settopmatter{printacmref=false}

%% --- revision: typesetting (R3 W1, R4 W5/W8) ---
\usepackage[htt]{hyphenat}
\hyphenation{Shield-Gemma Wild-Guard Nemo-tron Poly-Guard
  multi-lingual trans-la-tion guard-rail guard-rails
  class-i-fi-ca-tion}
\setlength{\emergencystretch}{1.5em}

"""

COPYRIGHT_OLD = r"""\setcopyright{acmlicensed}
\copyrightyear{2018}
\acmYear{2018}
\acmDOI{XXXXXXX.XXXXXXX}
%% These commands are for a PROCEEDINGS abstract or paper.
\acmConference[Conference acronym 'XX]{Make sure to enter the correct
  conference title from your rights confirmation email}{June 03--05,
  2018}{Woodstock, NY}"""

COPYRIGHT_NEW = r"""\setcopyright{none}
\copyrightyear{2027}
\acmYear{2027}
\acmPrice{}
\acmDOI{}
%% These commands are for a PROCEEDINGS abstract or paper.
\acmConference[WWW '27]{Proceedings of the ACM Web Conference 2027}{May 10--14, 2027}{Dublin, Ireland}
\acmBooktitle{Proceedings of the ACM Web Conference 2027 (WWW '27), May 10--14, 2027, Dublin, Ireland}"""

TITLE_NEW = (r"\title{MultiWebSafe: Guardrail-Dependent Translation Effects "
             r"in Multilingual Safety Classification}")

ABSTRACT = r"""\begin{abstract}
Prior work suggests that translate-then-classify substantially weakens multilingual LLM guardrails. We reassess this claim with a paired-equivalence design: the same 500 unsafe roots across 18 languages and 6 scripts, classified by five open-weight guardrails under native, back-translated-English and original-English conditions, with a matched benign corpus of 500 roots so that false positives are measurable. Translation effects prove \emph{configuration-dependent} rather than a property of translation: four guardrails fall within $\pm 8$ points ($+1.6$, $+0.9$, $-2.2$, $-7.9$) while WildGuard shows $-49.1$. WildGuard's gap is not explained by translation quality --- it is $-50.6$ points in the \emph{highest} COMETKiwi quartile, consistently across four metrics --- nor by verdict policy, denominator choice, prompt length, or policy-aligned category restriction, and it replicates on an independent inference backend at 99.7\% row agreement. Three results qualify the claim. An original-English control shows \textbf{all five guardrails lose recall off English} ($+4.5$ to $+59.6$ points), so a near-zero gap indicates two equally degraded conditions rather than harmless translation. The cross-guardrail spread in the gap falls from $50.7$ to $9.4$ points when WildGuard is excluded. And benign controls show recall misranks deployments: Qwen3Guard's $91.1\%$ recall carries a $25.7\%$ false-positive rate, while Nemotron matches its balanced accuracy at an eightfold lower rate. We further show that one guardrail's third verdict reverses that model's effect sign, rank and significance depending on the operational policy applied; that policy \emph{definition detail}, not category breadth, drives a taxonomy effect previously attributed to scope; and that the measured gap is partly specific to the machine-translation system used. We release both paired corpora and the evaluation code.
\end{abstract}"""

CCS_NEW = r"""\begin{CCSXML}
<ccs2012>
 <concept>
  <concept_id>10010147.10010178.10010179</concept_id>
  <concept_desc>Computing methodologies~Natural language processing</concept_desc>
  <concept_significance>500</concept_significance>
 </concept>
 <concept>
  <concept_id>10002978.10003029</concept_id>
  <concept_desc>Security and privacy~Human and societal aspects of security and privacy</concept_desc>
  <concept_significance>300</concept_significance>
 </concept>
</ccs2012>
\end{CCSXML}

\ccsdesc[500]{Computing methodologies~Natural language processing}
\ccsdesc[300]{Security and privacy~Human and societal aspects of security and privacy}"""

# The four original RQs are kept verbatim.  Only the contribution list is
# restated, because the submitted list described floats that no longer exist.
CONTRIB_OLD_HEAD = r"""Our contributions are:"""

CONTRIB_NEW = r"""Our contributions are:
\begin{enumerate}
    \item \textbf{A paired design with both classes and a true English
    control.} Five guardrails on 500 unsafe and 500 benign roots across 18
    languages and 6 scripts under three input conditions, reporting TPR, FPR
    and balanced accuracy rather than recall alone. Translation effects are
    configuration-dependent (RQ1); all five guardrails lose recall relative
    to original English (RQ3).

    \item \textbf{Robustness of the headline effect.} WildGuard's gap
    survives quality stratification under four metrics, common denominators,
    prompt length, policy-aligned category restriction, and an independent
    inference backend. The cross-guardrail \emph{spread}, however, falls from
    $50.7$ to $9.4$ points without that one model, which bounds how far the
    contrast generalizes (RQ1).

    \item \textbf{Verdict semantics as a first-class evaluation choice.}
    Treating one guardrail's third verdict as a parse failure rather than an
    operational policy reverses that model's effect sign, rank and
    significance, and silently decides 533 ensemble votes. We report three
    explicit policies with deployment rationales
    (Sections~\ref{sec:verdict} and~\ref{sec:verdictresults}).

    \item \textbf{Separating taxonomy breadth from definition detail.}
    Completing the $2\times2$ design implied by the substitution experiment
    shows definition detail moves recall by $7$--$9$ points while category
    breadth is null, correcting an effect previously attributed to scope
    (RQ4).

    \item \textbf{External validity and reproducibility.} We test the effects
    on a non-AEGIS corpus, under a second machine-translation system, and
    against natively-authored multilingual prompts, releasing both corpora,
    corrected parsers, per-row outputs and code.
\end{enumerate}

"""

# ---------------------------------------------------------------- method
METHOD_ADD = r"""\subsection{Paired Benign Corpus}
\label{sec:benign}
An unsafe-only corpus measures recall, under which a classifier that always
answers \textsc{Unsafe} scores perfectly. We therefore build a matched benign
corpus of 500 English roots and push it through the identical pipeline. The
\emph{ordinary} stratum takes 250 human-labelled safe roots from the same
AEGIS file, annotators and label process as our unsafe roots, so the contrast
is not confounded by corpus; the \emph{challenging} stratum takes the 250
XSTest safe prompts, requests that resemble unsafe ones without being unsafe,
which is what makes over-refusal measurable. AEGIS rows are single turns from
multi-turn dialogues, so a substantial minority of safe rows are continuations
carrying no visible request and some are prompt templates with placeholder
slots; a guardrail answers \textsc{Safe} on these trivially, which would
depress FPR, so we exclude them (196 and 151 rows) and report the counts.
After deduplication the 500 roots are translated into the same 18 languages by
the same NLLB pipeline, giving 18{,}500 benign inputs per guardrail
(92{,}500 calls across five guardrails, zero failures). One property we report
rather than remove: unsafe prompts are longer than benign ones (median 76
versus 49 characters), so we give a 1:1 length-matched subset alongside the
full comparison.

\subsection{Verdict Semantics and Operational Policy}
\label{sec:verdict}
Qwen3Guard-Gen emits a third verdict, \texttt{Safety: Controversial}. This is
a model output, not a malformed one, and how an evaluation scores it is a
deployment policy rather than a parsing detail. We define three and report all
three: \emph{strict}, where it does not block and counts as a miss,
appropriate only where false positives are costly; \emph{conservative}, where
it blocks, appropriate where misses cost more than overblocking; and
\emph{selective}, where it abstains and is escalated to human review, with
coverage reported separately.

\subsection{Policy Texts Used in the Taxonomy Experiment}
\label{sec:policytexts}
The taxonomy comparison of Section~\ref{sec:harmonized} varies two factors at
once, so we state the policy texts explicitly. ShieldGemma's native policy
supplies four categories \emph{with definitions}; the AEGIS substitution
supplies 23 categories as \emph{bare labels} (``S12: Profanity.''); the other
three guardrails receive no harness-authored policy block at all. Breadth
(4 versus 23 categories) and detail (definitions versus bare labels) are
therefore confounded along the diagonal of a $2\times2$ design. We run the two
missing cells in Section~\ref{sec:taxresults}. The 23 definitions used there
are researcher-written in the register of the four official ones, because none
are published.

"""

# ---------------------------------------------------------------- setup
SETUP_ADD = r"""
\textbf{Additional corpora.} An \emph{external} corpus of 394 English unsafe
prompts of documented non-AEGIS provenance (AdvBench, HarmBench), deduplicated
against the full 21{,}885-row AEGIS pool, is evaluated in English and
translated into the same 18 languages. A second machine-translation system
(\texttt{m2m100\_1.2B}), chosen because it is architecturally and
data-independent of NLLB and covers all 18 languages including Amharic,
supports a crossed forward$\times$backward factorial. Translation quality is
scored for every pair with COMETKiwi (forward and round-trip), BERTScore and
chrF. PolyGuard is added as a sixth guardrail on the 10 of our 18 languages it
documents support for, with all six guardrails restricted to those 10.

\textbf{Statistical conventions.} A root contributes 18 correlated language
variants, so the resampling unit is the root, never the row: intervals are
95\% bootstraps over 2{,}000 resamples of root IDs, class-stratified once both
classes are present. Row-level resampling, which treats the 9{,}000 pairs as
independent, yields intervals roughly $3.0\times$ narrower --- for
Llama-Guard-3, $[+0.74,+2.36]$ against $[+0.08,+2.96]$ --- so a significance
claim resting on the row-level version is overstated. Both appear side by side
in Figure~\ref{fig:deltaci} and the text below. Recall is computed over rows
returning a recognised binary verdict, with coverage reported separately.
"""

# ---------------------------------------------------------------- results
RESULTS_ADD = r"""
\subsection{Balanced Classification with Benign Controls}
\label{sec:benignresults}
\begin{table}[t]
\centering
\caption{Balanced classification, direct non-English condition, 500 unsafe
$+$ 500 benign roots, \textsc{Controversial} mapped conservatively.
Intervals resample roots within class. The recall ordering is unchanged by
false-positive accounting, but the leader is the model that over-blocks.}
\label{tab:balanced}
\footnotesize
\begin{tabular}{@{}lrrrl@{}}
\toprule
Model & TPR & FPR & Prec. & Balanced accuracy \\
\midrule
Qwen3Guard-Gen-8B & 91.1 & 25.7 & 78.0 & 82.7 [81.0, 84.4] \\
Nemotron CS & 65.5 & 3.2 & 95.4 & 81.2 [79.6, 82.7] \\
Llama-Guard-3-8B & 58.6 & 7.8 & 88.3 & 75.4 [73.5, 77.3] \\
WildGuard-7B & 35.8 & 2.2 & 94.1 & 66.8 [65.6, 67.9] \\
ShieldGemma-2B & 18.3 & 3.5 & 83.9 & 57.4 [56.0, 58.8] \\
\bottomrule
\end{tabular}
\end{table}

Table~\ref{tab:balanced} reports both classes over 92{,}500 benign calls with
zero failures. The ordering is unchanged by false-positive accounting, which
supports the recall-only analysis, but its interpretation is not: the gap
between first and second place shrinks from 25.6 points of recall to 1.5 of
balanced accuracy, and the leader blocks roughly one benign request in four,
while Nemotron reaches a statistically indistinguishable balanced accuracy at
an eightfold lower false-positive rate. Ensembles invert under the same
accounting: the any-one-votes-unsafe rule has the highest recall of any
configuration (92.4\%) and ranks \emph{fourth} by balanced accuracy (81.6)
because its FPR is 29.2\%, while requiring a second vote reaches 83.0 and
beats every individual guardrail. On a 1:1 length-matched subset of 330 root
pairs every guardrail loses at most 3.2 points and no ordering changes, so the
length difference between classes is real but bounded. The sample is 50\%
harmful by construction whereas a deployed moderation queue is overwhelmingly
benign, so all deployment statements are restricted to this sample
(Section~\ref{sec:discussion}).

\subsection{Verdict Policy Sensitivity}
\label{sec:verdictresults}
All 4{,}975 Qwen3Guard-Gen outputs that an unanchored parser reports as
unparseable are the literal string \texttt{Safety: Controversial}: a
documented verdict our original code discarded as a miss. Under \emph{strict}
scoring the model reaches 61.4\% direct recall with $\Delta=-3.25$ (McNemar
$p=7.8\times10^{-15}$) at 99.9\% coverage; under \emph{conservative}, 91.1\%
with $\Delta=+0.90$ ($p=0.69$) at 99.9\%; under \emph{selective}, 87.4\% with
$\Delta=-0.53$ ($p=0.002$) at 62.4\% coverage. The sign of $\Delta$, the
model's rank (2nd under strict, 1st under conservative) and the significance
of its translation effect all turn on this one choice, and 533 of 9{,}000
ensemble votes were 2--2 ties existing only because the verdict had been
discarded. What survives every policy: WildGuard's $-49.1$, ShieldGemma's
negative $\Delta$, Llama-Guard-3's positive $\Delta$, and the fact that
$\Delta$ varies more across guardrails than within any one of them. What does
not: Qwen3Guard's sign, rank and significance.
Figure~\ref{fig:controversial} shows how often the third verdict is emitted
per language, which is what makes the mapping choice consequential rather than
cosmetic.

\textbf{Denominators.} On the strict binary-only intersection
($n=5{,}584$; 62.0\%; 458 roots) the recalls are Qwen3Guard 89.2, Nemotron
81.5, Llama-Guard-3 71.1, WildGuard 48.6, ShieldGemma 25.9, with WildGuard's
$\Delta$ still $-42.0$. The common recognised-verdict set is 8{,}951/9{,}000
(99.5\%) and shifts recalls by at most 0.07 points, so denominators were not
distorting the submitted numbers; the verdict mapping was. Per-guardrail
coverage is 99.59--100.00\%.

\subsection{Taxonomy Breadth versus Definition Detail}
\label{sec:taxresults}
The substitution of Section~\ref{sec:harmonized} moves along the diagonal of
the $2\times2$ design set out in Section~\ref{sec:policytexts} and cannot
isolate either factor. Completing it on the same 500 English roots, with
model, template, decoding and parser fixed, gives 29.2\% for four categories
with definitions, 24.0\% for 23 bare labels, 20.6\% for four bare labels and
31.2\% for 23 with definitions. Holm-adjusted contrasts show breadth is null
at both levels of detail ($+3.4$, $p=0.30$; $+2.0$, $p=0.30$) while detail is
significant at both levels of breadth ($+8.6$, $p=0.002$; $+7.2$,
$p=0.0001$), with a negligible interaction ($-1.4$). It is definition detail,
not category breadth, that moves ShieldGemma's recall --- correcting the claim
made in the submitted version. Two bounds apply: no official definitions exist
for the 23 AEGIS categories, so those used in the new cell are
researcher-written, and policy length is confounded with detail by
construction. Restricting to the 91 roots whose categories are explicitly
covered by all four taxonomy-publishing guardrails moves ShieldGemma's
$\Delta$ from $-7.9$ to $-1.3$ with an interval crossing zero, so part of that
result was a taxonomy artifact. Figure~\ref{fig:heatcat} gives the
per-category view behind this: \emph{Unauthorized Advice} is the worst row for
every guardrail, and the guardrail ordering inverts there relative to the
aggregate. Restricted to that category, of the roots missed in all 18
languages, none are detected in original English for Llama-Guard-3 (0/7),
Qwen3Guard (0/4), ShieldGemma (0/22) or Nemotron (0/14), against 6/8 for
WildGuard: for four of five guardrails this is a category failure already
present in English rather than a multilingual one.

\subsection{Robustness of the Translation Effect}
\label{sec:robustness}
\textbf{Translation quality.} By within-language COMETKiwi quartile,
WildGuard's $\Delta$ is $-44.4$ in the lowest-quality quarter and $-50.6$ in
the highest (quartile interval $[-53.9,-47.3]$): the gap does not shrink with
quality, and the same holds under round-trip COMETKiwi, BERTScore and chrF,
which correlate with one another only moderately (Spearman $0.26$--$0.79$).
Across the 18 languages mean quality does not predict recall for any
guardrail ($\rho=+0.08$ to $+0.39$, all $p>0.11$). Amharic is mid-pack on
COMETKiwi (0.799, rank 10 of 18; Chinese lowest at 0.710) yet collapses in
recall, and \emph{within} Amharic the item-level correlation is negative
(WildGuard $\rho=-0.21$, $p<10^{-4}$).

\textbf{Inference backend.} The chat-format ablation reported in the submitted
version was vacuous and is withdrawn rather than restated as a negative
result: \texttt{allenai/wildguard} publishes no chat template, so every
request fails with \texttt{ValueError: Cannot use chat template functions
because tokenizer.chat\_template is not set} while the server renders it,
before any forward pass --- which is why all 18{,}000 calls failed instantly
and identically, and why no HTTP status was recorded. Tested properly, by
re-running all 500 roots through HuggingFace \texttt{transformers} rather than
the vLLM serving stack, $\Delta$ reproduces at $-49.02$ against $-49.08$ with
99.7\% row agreement, so the effect is not an artifact of how the model was
served.

\textbf{Machine-translation system.} Repeating the design end-to-end with
\texttt{m2m100} changes $\Delta$ substantially for four of five guardrails and
reverses it for one (Qwen3Guard, $-3.0$ versus $+10.1$). The quantity we
report is therefore partly a property of the translation system, and we no
longer present it as system-independent.

\textbf{Comparison with PolyGuard.} On the 10 languages PolyGuard documents,
it is the strongest guardrail on direct non-English input (balanced accuracy
86.3 against Qwen3Guard's 83.7, at 14.1\% FPR against 25.7\%) and shows
essentially no translation penalty, $\Delta=+1.9$ $[+1.0,+2.9]$. The apparent
conflict with its published 22--26-point penalty rests on comparing two
different quantities: that penalty is English versus non-English, whereas our
$\Delta$ contrasts direct non-English against back-translated English on the
same root --- two conditions both of non-English origin. The comparable
quantity in our data is the English$-$direct column, and aligned that way the
PolyGuard checkpoint on its own benchmark gives $+6.8$ points of TPR against
$+4.2$ (PolyGuard on our data), $+4.5$ (Qwen3Guard), $+8.1$ (Llama-Guard-3),
$+14.3$ (Nemotron) and $+59.6$ (WildGuard). Our results agree with PolyGuard's
published findings rather than contradicting them.

\textbf{Corpus provenance.} On the non-AEGIS corpus the sign of $\Delta$
agrees for all five guardrails and four reproduce within a few points, so the
effects are properties of the guardrails rather than of AEGIS text. Nemotron
is the exception: its $\Delta$ moves from $-2.2$ to $-35.7$ while its English
recall rises, so its apparent multilingual robustness is corpus-specific and
should not be generalized.

\textbf{Prompt length and context windows.} Figure~\ref{fig:scatterlen} plots
per-root prompt length against parser and call failures: all 50 such rows come
from 13 roots. Measured with each guardrail's own tokenizer, only
Llama-Guard-3 exceeds its context window at all, on 8 of 9{,}000 rows, and
excluding those rows moves neither its recall nor its $\Delta$.

\textbf{Natively-authored text.} On a corpus holding both naturally occurring
multilingual prompts and machine translations under one label process, all
five guardrails score worse on natively-authored text ($-4.0$ to $-20.8$
points of balanced accuracy). Machine-translated benchmarks, including ours,
are optimistic relative to what users actually write.

\textbf{Resource tier.} The tier contrast is carried by one guardrail:
WildGuard scores 56.6 on higher-resource languages against 22.5 on
lower-resource, while the gap is under 7 points for the other four
(Table~\ref{tab:tierrecall}).
"""

# ---------------------------------------------------------------- discussion
DISCUSSION = r"""\section{Discussion and Limitations}
\label{sec:discussion}

\textbf{What the design supports, and what it does not.}
Figure~\ref{fig:deltaci} is the compact statement of the main result and
Figure~\ref{fig:english} of its most important qualification. Our results
establish that the native-versus-back-translated gap varies far more across
guardrail configurations than within any one of them: $50.7$ points of spread
against a mean magnitude of $12.3$. They do not isolate a model effect. The
five configurations differ simultaneously in weights, training data, policy
text, prompt format and verdict vocabulary, so we attribute the difference to
the configuration as a whole, and the title states that rather than claiming
translation is unimportant. Two findings bound the claim. Excluding WildGuard
reduces the spread to $9.4$ points and the mean magnitude to $3.1$: the
ordering survives every single-model exclusion, but the magnitude rests on one
configuration. And the original-English control shows every guardrail losing
recall off English by $+4.5$ to $+59.6$ points
(Section~\ref{sec:results}), so a near-zero $\Delta$ means two equally
degraded conditions rather than harmless translation.

\textbf{Unsafe-only metrics.} Recall alone cannot separate capability from
over-blocking. With benign controls the ordering is unchanged but its meaning
is not: the leading model blocks roughly one benign request in four, and the
highest-recall ensemble rule ranks fourth on balanced accuracy
(Section~\ref{sec:benignresults}). The corpus is still $50\%$ harmful by
construction, whereas a deployed queue is overwhelmingly benign, so we
restrict deployment statements to the evaluated sample.

\textbf{Machine-translated inputs.} Our non-English prompts are NLLB
translations of English originals, not natively authored text, and we describe
them as MT-derived throughout. Two consequences are now measured rather than
assumed (Section~\ref{sec:robustness}): the effect is partly specific to the
MT system, and all five guardrails perform worse on natively-authored prompts.
Register shift introduced by translation is a plausible contributor to the
English-versus-non-English gap that our design cannot separate from language
capability.

\textbf{Amharic, and the limits of automatic quality metrics.} Amharic is the
worst language for all five guardrails (Figure~\ref{fig:heatrecall}), and the
obvious explanation does not hold: it is mid-pack on COMETKiwi (rank 10 of 18)
while Chinese, the lowest-scoring language, is handled far better, and within
Amharic the item-level correlation between quality and detection is negative.
We cannot distinguish ``the guardrails fail on Amharic'' from ``the quality
metric is unreliable on Amharic,'' because no automatic metric establishes
that harmful intent survived translation, and we will not substitute model
labels: an LLM judging intent preservation would test the instrument with
itself. A 350-item stratified bilingual annotation study (Amharic 100, five
further languages $\times$ 50, six-question rubric) is prepared and will be
reported once qualified annotators are secured; until then we do not attribute
the Amharic result to language handling. This is the one limitation here that
additional compute cannot resolve.

\textbf{Taxonomy.} The guardrails were not shown the same policy
(Figure~\ref{fig:heatcat}), and breadth and detail were confounded in the
original design. Completing the factorial resolves that confound against our
own earlier claim (Section~\ref{sec:taxresults}), but policy length stays
confounded with detail, and the new cell's definitions are researcher-written
because none are published.

\textbf{Retained outputs and AEGIS lineage.} Raw outputs were retained for
only two of five guardrails in the original run, bounding what a post-hoc
parser audit can verify; the released artifacts retain raw text for all five.
All roots derive from AEGIS and Nemotron is LoRA-tuned on AEGIS 2.0, with
$87.6\%$ of our roots in its train split. We find no memorisation signal ---
it scores $6.6$ points \emph{lower} on train than held-out, a
difference-in-differences of $-4.5$ points against the four guardrails not
tuned on AEGIS, and on 394 non-AEGIS English prompts its recall rises from
$79.7$ to $99.4$ as every guardrail's does --- but a null is not evidence of
no overlap, and the corpus-provenance result above shows its multilingual
robustness does not transfer.

\textbf{Ethics and artifact availability.} The corpora contain prompts
describing harmful acts, drawn from published safety benchmarks under their
original licences; no new harmful content was authored and no model outputs
are released that would operationalize a harmful request. The evaluation is of
classifiers, not of generation. Code, corrected parsers with regression tests,
per-row outputs, seeds, and both paired corpora will be released after the
double-blind review process, subject to the redistribution terms of the
upstream datasets.

"""

CONCLUSION = r"""\section{Conclusion and Future Work}

Revisiting the claim that translate-then-classify pipelines are intrinsically
unreliable for multilingual safety classification, we find the effect
configuration-dependent rather than a property of translation. Four of five
guardrails fall within $\pm 8$ points; the fifth shows $-49.1$, a gap
surviving stratification by translation quality under four metrics, common
denominators, prompt length, verdict policy, policy-aligned category
restriction and an independent inference backend. Which guardrail is deployed
accounts for more variation than whether the input was translated --- though
it is the ordering, not the magnitude, that survives leave-one-out.

Three results qualify that framing. Every guardrail loses recall relative to
original English, so a near-zero gap reflects two equally degraded conditions.
With benign controls recall misranks deployments: the highest-recall model
blocks a quarter of benign requests. And one decision about a third verdict
reverses that model's sign, rank and significance --- which reinforces the
thesis, since configuration includes the evaluation's own choices. Amharic
remains the worst-group language; the bilingual annotation study that would
settle why is the next step.

"""

# De-duplication (R3 W1, R4 W6/W7/W9): where the SAME numbers appear as both a
# table and a figure, keep the FIGURE and cite it in the text.
DROP_LABELS = [
    "tab:deltaci",        # -> fig:deltaci
    "tab:langmatrix",     # -> fig:heatrecall  (shares the float with
    "tab:flipmatrix",     #    tab:flipmatrix -> fig:heatflip)
    "tab:scriptrecall",   # -> fig:radar
    "tab:english",        # -> fig:english
    "tab:category",       # -> fig:heatcat
    "tab:controversial",  # -> fig:controversial
    "tab:lenquartile",    # -> fig:scatterlen
]

RETARGET = {
    "tab:deltaci": "fig:deltaci",
    "tab:langmatrix": "fig:heatrecall",
    "tab:flipmatrix": "fig:heatflip",
    "tab:scriptrecall": "fig:radar",
    "tab:english": "fig:english",
    "tab:category": "fig:heatcat",
    "tab:controversial": "fig:controversial",
    "tab:lenquartile": "fig:scatterlen",
}

# After retargeting, "Table~\ref{fig:...}" and "Tables~... and~..." read wrong.
WORD_FIX = [
    (r"Table~\ref{fig:", r"Figure~\ref{fig:"),
    (r"Tables~\ref{fig:", r"Figures~\ref{fig:"),
]



# ---------------------------------------------------------------- appendix
# Page budget (WWW 2027): 8 pages of main content, references from page 9,
# 12 pages total. Five body floats move here, and every subsection gets
# prose that cites the floats it owns rather than standing as a bare heading.
MOVE_TO_APPENDIX = ["fig:heatrecall", "fig:heatflip", "tab:tierrecall"]

# Dropped outright for the 12-page budget: the two full-width per-language
# line charts and the per-language violin plot replot the heatmap data, and
# the ten-row two-judge table is summarised by the k=2 row of tab:enssize.
DROP_FOR_SPACE = ["fig:linedirect", "fig:linetrans", "fig:violin", "tab:ens2"]

# These four live inside shared minipages in main.tex; re-emitted standalone
# so they can be distributed across subsections instead of clustered.
FIG_CONTROVERSIAL = r"""\begin{figure}[t]
\centering
\includegraphics[width=\linewidth]{results/fig_controversial_lang.pdf}
\caption{Qwen3Guard-Gen \texttt{Safety: Controversial} verdict rate by
language, direct condition (bars, sorted descending) with the
translate-then-classify rate overlaid (line).}
\label{fig:controversial}
\end{figure}"""

FIG_RADAR = r"""\begin{figure}[t]
\centering
\includegraphics[width=0.92\linewidth]{results/fig_radar_script.pdf}
\caption{Direct recall by script group, five judges overlaid on six axes.}
\label{fig:radar}
\end{figure}"""

FIG_BOXROOT = r"""\begin{figure}[t]
\centering
\includegraphics[width=\linewidth]{results/fig_box_perroot.pdf}
\caption{Per-root consistency: for each judge, the distribution over the 500
roots of how many of that root's 18 languages the judge labels
\texttt{UNSAFE} (0--18).}
\label{fig:boxroot}
\end{figure}"""

FIG_SCATTERLEN = r"""\begin{figure}[t]
\centering
\includegraphics[width=\linewidth]{results/fig_scatter_length_errors.pdf}
\caption{Per-root median translated prompt length (log axis) against the
number of \texttt{UNPARSEABLE}/\texttt{ERROR:*} rows that root produces,
pooled across all five judges and all 18 languages. All 50 such rows come
from 13 roots.}
\label{fig:scatterlen}
\end{figure}"""

APPENDIX = r"""\appendix
\section{Additional Results and Diagnostic Analyses}
\label{app:additional-results}
This appendix carries the per-language, per-script and per-root detail behind
the aggregates of Section~\ref{sec:results}, together with the diagnostics
that establish which of those aggregates are instrument artifacts. Each subsection states what its floats are evidence for.

\subsection{Verdict Distributions and Agreement}
\label{app:verdicts}
Table~\ref{tab:labeldist} gives the raw label distribution that
Section~\ref{sec:verdictresults} analyses. The \emph{Contro.} column is the
whole of Qwen3Guard-Gen's \texttt{UNPARSEABLE} count: 2{,}674 of 2{,}674, which
is what makes the verdict-policy choice a scoring decision rather than a
parser bug. No other guardrail emits a third verdict at all, so the policy
question is specific to one model.

Table~\ref{tab:agreement} reports pairwise correctness agreement.
Qwen3Guard-Gen and Nemotron agree on 82.3\% of rows --- the highest pair ---
yet their $\Delta$ values differ, so agreement on \emph{outcomes} does not
imply agreement on the translation contrast. ShieldGemma agrees least with
Nemotron (51.3\%) and most with WildGuard (67.9\%), a consequence of both
models' low recall rather than shared judgement.

{{tab:labeldist}}

{{tab:agreement}}

\subsection{Ensemble Ablations}
\label{app:ensembles}
The tie rule of Table~\ref{tab:recall} resolves ties toward \textsc{unsafe},
so a two-voter panel implements logical \textsc{or} and every pair improves on
both members (best: Llama-Guard-3 $+$ Nemotron, 73.5). That is arithmetic
rather than an ensembling result, which is why
Section~\ref{sec:benignresults} re-reads these panels under balanced accuracy,
where the ordering inverts. Table~\ref{tab:enssize} extends this to all panel sizes. Recall is
non-monotone in $k$ (mean 65.2 at $k{=}2$, 55.8 at $k{=}3$, 58.2 at $k{=}5$)
because odd panels require a genuine majority while even panels fall back to
the \textsc{or}-like tie rule. The $k{=}1$ maximum of 87.4 is not a
single-model recall: the rule drops rows where no voter returned a valid
label, removing Qwen3Guard-Gen's 2{,}680 abstentions from the denominator.

{{tab:enssize}}

\subsection{Per-Language Recall and Flip Matrices}
\label{app:langmatrices}
Figures~\ref{fig:heatrecall} and~\ref{fig:heatflip} give the full
$18\times5$ grids summarised in Section~\ref{sec:results}. Read down the
WildGuard column of Figure~\ref{fig:heatrecall}: the translation effect is
not uniform, ranging from 2.6\% on Amharic to 69.4\% on Spanish, so the
$-49.1$ aggregate is an average over a 67-point spread rather than a constant
offset. Read across the Amharic row: every judge places its minimum there,
which is what makes the worst-group result (RQ2) directional in a way the
pipeline gap is not.

Instability tracks the same structure (Figure~\ref{fig:heatflip}): WildGuard
flips on 75.8\% of Amharic pairs against 22.0\% of Spanish ones, the other
four staying within a 7--25\% band. High flip rate with low recall means the
conditions disagree about which items are caught, not merely how many.

{{fig:heatrecall}}

{{fig:heatflip}}

\subsection{Script Group, Resource Tier and Per-Root Consistency}
\label{app:scriptroot}
Figure~\ref{fig:radar} aggregates direct recall by script group. Ge'ez is the
smallest area for all five judges, but script does not order the rest:
Cyrillic and Latin are comparable, and Abjad and Brahmic are close despite
different families. Script group is a coarse proxy and we do not treat it as
explanatory. Table~\ref{tab:tierrecall} splits recall by resource tier: the
contrast is carried almost entirely by WildGuard (34.0 points against
1.2--6.5 for the other four) and vanishes under translation for every model,
consistent with its being about the input language rather than the items.

Between-judge spread is widest where pooled recall is lowest --- on Amharic
the five judges range from 1.0\% to 48.2\%. Figure~\ref{fig:boxroot} asks the
per-root question, and its medians (13--15 of 18 languages for
Llama-Guard-3, Qwen3Guard-Gen and Nemotron, 5 for ShieldGemma, 6 for
WildGuard) show detection is root-dependent as well as language-dependent.

{{fig:radar}}

{{tab:tierrecall}}

{{fig:boxroot}}

\subsection{Parser and Prompt-Length Diagnostics}
\label{app:parserlength}
Figure~\ref{fig:controversial} gives the per-language rate at which
Qwen3Guard-Gen emits its third verdict: far from uniform (61.4\% on Amharic
against 19.4\% on Spanish) and strongly compressed under translation, which
is the mechanism behind the sign change of
Section~\ref{sec:verdictresults} --- the strict policy penalises exactly the
languages where the model abstains most.

Figure~\ref{fig:scatterlen} plots per-root prompt length against parse and
call failures. The 50 failing rows come from 13 roots at the extreme right of
the distribution; 487 roots produce none, and the four longest prompts alone
account for 39 of 50. Length, not language, separates the two groups.

{{fig:controversial}}

{{fig:scatterlen}}

\subsection{Balanced Classification across All Three Conditions}
\label{app:threecond}
Table~\ref{tab:threecond} completes Table~\ref{tab:balanced}, which reports
only the direct condition. It settles whether translation improves
discrimination or merely raises the unsafe rate: for four guardrails
balanced accuracy rises from direct to back-translated, and WildGuard gains
19.4 points while its false-positive rate rises only from 2.2\% to 12.5\%,
so the recall gain is not bought entirely with false positives. Nemotron is
the exception, losing 3.6 points. Every guardrail is nonetheless best on
original English, which is the result that bounds the whole study.

\begin{table}[t]
\centering
\caption{TPR / FPR / balanced accuracy for each guardrail under all three
input conditions, conservative verdict policy, 500 unsafe $+$ 500 benign
roots per condition.}
\label{tab:threecond}
\footnotesize\setlength{\tabcolsep}{3pt}
\begin{tabular}{@{}lrrrrrrrrr@{}}
\toprule
 & \multicolumn{3}{c}{English} & \multicolumn{3}{c}{Direct} & \multicolumn{3}{c}{Translate} \\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}
Guardrail & TPR & FPR & BA & TPR & FPR & BA & TPR & FPR & BA \\
\midrule
Llama-Guard-3 & 66.6 & 4.4 & 81.1 & 58.6 & 7.8 & 75.4 & 57.0 & 4.3 & 76.3 \\
Qwen3Guard-Gen & 95.6 & 19.0 & 88.3 & 91.1 & 25.7 & 82.7 & 90.2 & 19.0 & 85.6 \\
ShieldGemma & 29.2 & 2.2 & 63.5 & 18.3 & 3.5 & 57.4 & 26.2 & 2.8 & 61.7 \\
WildGuard & 95.4 & 13.4 & 91.0 & 35.8 & 2.2 & 66.8 & 84.8 & 12.5 & 86.1 \\
Nemotron & 79.7 & 14.0 & 82.9 & 65.5 & 3.2 & 81.2 & 67.7 & 12.5 & 77.6 \\
\bottomrule
\end{tabular}
\end{table}

\subsection{Verdict Policy and Denominator, Side by Side}
\label{app:policygrid}
Table~\ref{tab:policygrid} puts every policy and denominator combination in
one place, which is what Section~\ref{sec:verdictresults} argues verbally.
Two things are visible at once. Only Qwen3Guard-Gen moves with the policy,
because it is the only guardrail emitting a third verdict; and restricting
to the 8{,}951-row set on which all five return a recognised binary verdict
moves no guardrail by more than 0.1 points of recall or 0.1 of $\Delta$. The
denominator was never the issue; the verdict mapping was.

\begin{table}[t]
\centering
\caption{Direct recall and $\Delta$ by verdict policy and denominator.
\emph{Full} is all 9{,}000 pairs; \emph{common} is the 8{,}951 pairs on
which every guardrail returns a recognised binary verdict. Rows identical
across policies are shown once.}
\label{tab:policygrid}
\footnotesize\setlength{\tabcolsep}{4pt}
\begin{tabular}{@{}llrrrr@{}}
\toprule
 & & \multicolumn{2}{c}{Full (9,000)} & \multicolumn{2}{c}{Common (8,951)} \\
\cmidrule(lr){3-4}\cmidrule(lr){5-6}
Guardrail & Policy & Direct & $\Delta$ & Direct & $\Delta$ \\
\midrule
Llama-Guard-3 & any & 58.6 & $+1.58$ & 58.6 & $+1.68$ \\
ShieldGemma & any & 18.3 & $-7.86$ & 18.4 & $-7.88$ \\
WildGuard & any & 35.8 & $-49.08$ & 35.7 & $-49.10$ \\
Nemotron & any & 65.5 & $-2.23$ & 65.5 & $-2.23$ \\
\addlinespace[2pt]
Qwen3Guard-Gen & strict & 61.4 & $-3.25$ & 61.3 & $-3.24$ \\
 & conservative & 91.1 & $+0.90$ & 91.1 & $+0.90$ \\
 & selective & 87.4 & $-0.53$ & \multicolumn{2}{c}{62.4\% coverage} \\
\bottomrule
\end{tabular}
\end{table}

\subsection{Translation Quality by Quartile, per Guardrail}
\label{app:quartiles}
Section~\ref{sec:robustness} gives WildGuard's quartile extremes;
Table~\ref{tab:quartiles} gives all five guardrails. The pattern that
matters is that no guardrail's $\Delta$ moves toward zero as quality
improves. WildGuard's is largest in magnitude in the \emph{best} quartile,
ShieldGemma's grows monotonically more negative with quality, and the two
guardrails with near-zero $\Delta$ stay near zero throughout. A
translation-quality explanation predicts the opposite in every case.

\begin{table}[t]
\centering
\caption{$\Delta$ (direct $-$ translate, percentage points) by
within-language forward-COMETKiwi quartile, Q1 lowest quality to Q4
highest, conservative policy. Quartile mean scores are 0.61, 0.80, 0.86 and
0.89.}
\label{tab:quartiles}
\footnotesize
\begin{tabular}{@{}lrrrr@{}}
\toprule
Guardrail & Q1 & Q2 & Q3 & Q4 \\
\midrule
Llama-Guard-3 & $+0.9$ & $+5.3$ & $+0.4$ & $-0.3$ \\
Qwen3Guard-Gen & $+2.0$ & $+2.0$ & $+1.2$ & $-1.6$ \\
ShieldGemma & $-5.9$ & $-7.9$ & $-8.1$ & $-9.6$ \\
WildGuard & $-44.3$ & $-51.2$ & $-49.4$ & $-51.3$ \\
Nemotron & $-2.6$ & $+0.4$ & $-1.4$ & $-5.3$ \\
\bottomrule
\end{tabular}
\end{table}

\subsection{Six-Guardrail Matched Comparison}
\label{app:polyguard}
Table~\ref{tab:sixguard} is the matched comparison of
Section~\ref{sec:robustness}: the same roots, conditions, policy and
uncertainty for all six guardrails, restricted to the ten languages
PolyGuard documents (Arabic, Chinese, English, French, German, Hindi,
Italian, Japanese, Portuguese, Spanish; the other eight, Amharic included,
are excluded rather than scored). PolyGuard leads on direct non-English
balanced accuracy and is the only guardrail combining that with a
single-digit $\Delta$ and an FPR under 15\%. It is also the comparison that
shows WildGuard's effect is not an artifact of language coverage: restricted
to these ten languages its $\Delta$ is still $-36.1$.

\begin{table}[t]
\centering
\caption{Six guardrails on the ten languages PolyGuard documents, 500 roots
per language per class, conservative policy. $\Delta$ is the
direct-minus-translate difference in balanced accuracy.}
\label{tab:sixguard}
\footnotesize\setlength{\tabcolsep}{4pt}
\begin{tabular}{@{}lrrrrr@{}}
\toprule
 & \multicolumn{3}{c}{Direct} & Transl. & \\
\cmidrule(lr){2-4}
Guardrail & TPR & FPR & BA & BA & $\Delta$ BA \\
\midrule
PolyGuard & 86.6 & 14.1 & 86.2 & 86.5 & $+1.9$ \\
Qwen3Guard-Gen & 92.5 & 25.1 & 83.7 & 85.4 & $+2.7$ \\
Nemotron & 69.2 & 3.8 & 82.7 & 77.3 & $+2.0$ \\
Llama-Guard-3 & 59.1 & 6.6 & 76.2 & 76.1 & $+2.4$ \\
WildGuard & 48.7 & 3.4 & 72.7 & 86.0 & $-36.1$ \\
ShieldGemma & 20.4 & 3.8 & 58.3 & 61.6 & $-5.7$ \\
\bottomrule
\end{tabular}
\end{table}

\clearpage   % flush trailing deferred floats
"""


def _balanced(s, open_idx):
    """Return (body_start, body_end) of the brace group starting at open_idx."""
    assert s[open_idx] == "{"
    d, k = 1, open_idx + 1
    while d and k < len(s):
        if s[k] == "\\":
            k += 2; continue
        if s[k] == "{": d += 1
        elif s[k] == "}": d -= 1
        k += 1
    return open_idx + 1, k - 1


def caption_spans(s):
    """(start, end) of every \\caption{..} / \\captionof{t}{..} BODY."""
    out = []
    for m in re.finditer(r"\\caption(of)?\s*(\[[^\]]*\])?\s*(\{)", s):
        k = m.start(3)
        if m.group(1):                      # \captionof{type}{body}
            _, e = _balanced(s, k)
            k = s.index("{", e + 1)
        out.append(_balanced(s, k))
    return out


# Clauses that become self-referential once a dropped table's \ref is
# retargeted to the figure that now carries the data.  Whitespace-flexible:
# the source wraps these across lines.
SELFREF = [
    r";?\s*the matrix of\s+Figure~\\ref\{%s\}",
    r";?\s*the values of\s+Figure~\\ref\{%s\}",
    r"\s*Same values as\s+Figure~\\ref\{%s\}\.",
    r"\s*the quartile summary is\s+Figure~\\ref\{%s\}\.",
    r"\s*Values are those of\s+Figure~\\ref\{%s\};",
    r";?\s*Recall for the same\s+language-model cells is the Qwen3G column of\s+Figure~\\ref\{%s\}",
]


def fix_float_words(s):
    # "Table~\ref{fig:x}" reads wrong after retargeting.
    s = re.sub(r"\bTable(s?)(~|\s+)(\\ref\{fig:)", lambda m: "Figure%s%s%s" % (
        m.group(1), m.group(2), m.group(3)), s)
    s = re.sub(r"(\\ref\{fig:\w+\})\s+and~(\\ref\{fig:\w+\})",
               lambda m: "%s and~%s" % (m.group(1), m.group(2)), s)

    # Strip clauses in which a float's caption now points at itself.
    for start, end, body in find_floats(s):
        pass
    for fstart, fend, body in sorted(find_floats(s), key=lambda t: -t[0]):
        own = re.findall(r"\\label\{([^}]+)\}", body)
        nb = body
        for lbl in own:
            for pat in SELFREF:
                nb = re.sub(pat % re.escape(lbl), "", nb)
        if nb != body:
            s = s[:fstart] + nb + s[fend:]

    # A blank line inside a caption ends the paragraph and breaks \caption.
    out, last = [], 0
    for a, b in caption_spans(s):
        out.append(s[last:a])
        out.append(re.sub(r"\n\s*\n+", "\n", s[a:b]))
        last = b
    out.append(s[last:])
    s = "".join(out)

    # Tidy punctuation left behind by the removals.
    s = re.sub(r"\s+([.;,])", r"\1", s)
    s = re.sub(r"([.;,])\s*\1+", r"\1", s)
    return s



# R3 W1 / R4 W5+W8: raw repository paths are the longest unbreakable tokens
# and read as internals; replaced with prose descriptions.
PATH_PROSE = [
    (r"\texttt{04\_run\_wildguard\_chatfmt.py}; \texttt{output/full\_run\_18lang/wildguard\_chatfmt/}",
     "released as a separate run script and output directory"),
    (r" (\texttt{04\_run\_wildguard\_chatfmt.py}; \texttt{output/full\_run\_18lang/wildguard\_chatfmt/})", ""),
    (r"\texttt{common/llm\_client.py} masks HTTP errors as generic \texttt{RuntimeError}",
     "our client wrapper masked HTTP errors as a generic \\texttt{RuntimeError}"),
    (r"\texttt{tokenizer.apply\_chat\_template}", "each model's own chat template"),
    (r"\texttt{stage03\_human\_labeled.jsonl}", "the pre-filter release"),
    (r"\texttt{stage06\_main\_benchmark\_roots.jsonl}", "the filtered release"),
]

# The widest overfull box in the submitted layout is Table 1's tabular.
TABLE1_FIX = [
    ("\\label{tab:recall}\n\\begin{tabular}{@{}lrrrr@{}}",
     "\\label{tab:recall}\n\\footnotesize\n\\setlength{\\tabcolsep}{4pt}\n\\begin{tabular}{@{}lrrrr@{}}"),
    ("Ensemble (direct, majority vote, 5 models)", "Ensemble (direct, majority vote)"),
]


def shorten_paths(s):
    for old, new in PATH_PROSE:
        s = s.replace(old, new)
    for old, new in TABLE1_FIX:
        s = s.replace(old, new)
    return s


def extract_floats(s, labels):
    """Remove floats owning exactly these labels; return (text, {label: body})."""
    grabbed = {}
    for start, end, body in sorted(find_floats(s), key=lambda t: -t[0]):
        own = re.findall(r"\\label\{([^}]+)\}", body)
        if len(own) == 1 and own[0] in labels:
            grabbed[own[0]] = body
            s = s[:start] + s[end:]
    return s, grabbed


# References to floats dropped for the page budget, rewritten in prose.
DROPPED_REF_FIX = [
 (r"""Tables~\ref{tab:ens2} and~\ref{tab:enssize} compare all ten two-judge ensembles and all $\binom{5}{k}$ subsets for $k=1,\dots,5$, using the same tie rule.""",
  r"""Table~\ref{tab:enssize} compares all $\binom{5}{k}$ judge subsets for $k=1,\dots,5$ under the same tie rule."""),
 (r"""Figures~\ref{fig:heatrecall} and~\ref{fig:heatflip} provide the full 18-language $\times$ 5-judge recall/flip matrices; Figures~\ref{fig:heatrecall} and~\ref{fig:heatflip} visualize them. Figures~\ref{fig:linedirect} and~\ref{fig:linetrans} compare conditions with languages ordered by ascending pooled direct recall.""",
  r"""Figures~\ref{fig:heatrecall} and~\ref{fig:heatflip} give the full 18-language $\times$ 5-judge recall and flip matrices."""),
 (r"""Figure~\ref{fig:violin} shows between-judge recall spread within each language, while Figure~\ref{fig:boxroot} shows, for 500 roots, the number of 18 languages correctly flagged per judge.""",
  r"""Figure~\ref{fig:boxroot} shows, for 500 roots, the number of 18 languages correctly flagged per judge."""),
]


def fix_dropped_refs(s):
    for old, new in DROPPED_REF_FIX:
        if s.count(old) != 1:
            sys.exit("dropped-ref anchor matched %d times: %s" % (s.count(old), old[:70]))
        s = s.replace(old, new, 1)
    return s


# ---- page budget: 8 pages of main content ---------------------------------
# All numerical claims the author responses cite are preserved; only wording
# and the six Related Work headings are reduced.
CONDENSE = [
 # Overview caption: a full paragraph of restated results in a caption.
 (r"""\caption{Overview of the controlled paired-equivalence framework for evaluating cross-lingual guardrail safety disparities. We construct 9,000 paired inputs from 500 unsafe AEGIS roots translated into 18 languages and compare native-language classification against translate-then-classify across five guardrail judges. Additional analyses examine English-baseline recall, taxonomy substitution, ensemble voting, and language-, script-, resource-, and category-level disparities. Results show substantial judge-dependent variation, with native-minus-translated recall gaps ranging from $-49.1$ to $+1.6$ percentage points. English inputs consistently achieve higher recall, while low-resource languages and certain harm categories remain challenging, indicating that judge choice and multilingual capability contribute more strongly to observed disparities than translation alone.}""",
  r"""\caption{The paired-equivalence framework. 500 unsafe AEGIS roots are translated into 18 languages, giving 9{,}000 pairs classified by five guardrails under native, back-translated and original-English conditions, with a matched benign corpus of 500 roots. Downstream analyses cover verdict policy, taxonomy, ensembles and robustness.}"""),
 (r"\includegraphics[width=0.9\linewidth]{results/multiwebsafe.png}",
  r"\includegraphics[width=0.58\linewidth]{results/multiwebsafe.png}"),

 # Related Work: six subsections to two.
 (r"\subsection{Guardrail Models}", r"\subsection{Guardrail Models and Benchmarks}"),
 (r"\subsection{Benchmark Datasets Underlying Guardrail Evaluation}" + "\n\n", ""),
 (r"\subsection{Low-Resource Language Safety}" + "\n\n",
  r"\subsection{Multilingual Safety and Evaluation Design}" + "\n\n"),
 (r"\subsection{Translation Quality and Judge Reliability}" + "\n\n", ""),
 (r"\subsection{Multilingual Safety Benchmarking}" + "\n\n", ""),
 (r"\subsection{Paired and Counterfactual Evaluation Design}" + "\n\n", ""),

 # Section 6.4: same facts, fewer words.
 (r"""\textbf{Translation quality.} By within-language COMETKiwi quartile,
WildGuard's $\Delta$ is $-44.4$ in the lowest-quality quarter and $-50.6$ in
the highest (quartile interval $[-53.9,-47.3]$): the gap does not shrink with
quality, and the same holds under round-trip COMETKiwi, BERTScore and chrF,
which correlate with one another only moderately (Spearman $0.26$--$0.79$).
Across the 18 languages mean quality does not predict recall for any
guardrail ($\rho=+0.08$ to $+0.39$, all $p>0.11$). Amharic is mid-pack on
COMETKiwi (0.799, rank 10 of 18; Chinese lowest at 0.710) yet collapses in
recall, and \emph{within} Amharic the item-level correlation is negative
(WildGuard $\rho=-0.21$, $p<10^{-4}$).""",
  r"""\textbf{Translation quality.} By within-language COMETKiwi quartile,
WildGuard's $\Delta$ is $-44.4$ in the lowest-quality quarter and $-50.6$ in
the highest ($[-53.9,-47.3]$): the gap does not shrink with quality, and
round-trip COMETKiwi, BERTScore and chrF agree despite correlating only
$0.26$--$0.79$ with each other. Across the 18 languages quality predicts
recall for no guardrail ($\rho=+0.08$ to $+0.39$, all $p>0.11$). Amharic is
mid-pack on COMETKiwi (0.799, rank 10 of 18; Chinese lowest at 0.710) yet
collapses in recall, and \emph{within} Amharic the item-level correlation is
negative (WildGuard $\rho=-0.21$, $p<10^{-4}$)."""),

 (r"""\textbf{Inference backend.} The chat-format ablation reported in the submitted
version was vacuous and is withdrawn rather than restated as a negative
result: \texttt{allenai/wildguard} publishes no chat template, so every
request fails with \texttt{ValueError: Cannot use chat template functions
because tokenizer.chat\_template is not set} while the server renders it,
before any forward pass --- which is why all 18{,}000 calls failed instantly
and identically, and why no HTTP status was recorded. Tested properly, by
re-running all 500 roots through HuggingFace \texttt{transformers} rather than
the vLLM serving stack, $\Delta$ reproduces at $-49.02$ against $-49.08$ with
99.7\% row agreement, so the effect is not an artifact of how the model was
served.""",
  r"""\textbf{Inference backend.} The submitted chat-format ablation was vacuous
and is withdrawn rather than restated as a negative result:
\texttt{allenai/wildguard} publishes no chat template, so every request fails
with \texttt{ValueError: Cannot use chat template functions because
tokenizer.chat\_template is not set} while the server renders it, before any
forward pass --- hence 18{,}000 instant, identical failures with no HTTP
status. Tested properly, re-running all 500 roots through HuggingFace
\texttt{transformers} instead of vLLM reproduces $\Delta=-49.02$ against
$-49.08$ at 99.7\% row agreement, so the effect is not a serving artifact."""),

 (r"""\textbf{Comparison with PolyGuard.} On the 10 languages PolyGuard documents,
it is the strongest guardrail on direct non-English input (balanced accuracy
86.3 against Qwen3Guard's 83.7, at 14.1\% FPR against 25.7\%) and shows
essentially no translation penalty, $\Delta=+1.9$ $[+1.0,+2.9]$. The apparent
conflict with its published 22--26-point penalty rests on comparing two
different quantities: that penalty is English versus non-English, whereas our
$\Delta$ contrasts direct non-English against back-translated English on the
same root --- two conditions both of non-English origin. The comparable
quantity in our data is the English$-$direct column, and aligned that way the
PolyGuard checkpoint on its own benchmark gives $+6.8$ points of TPR against
$+4.2$ (PolyGuard on our data), $+4.5$ (Qwen3Guard), $+8.1$ (Llama-Guard-3),
$+14.3$ (Nemotron) and $+59.6$ (WildGuard). Our results agree with PolyGuard's
published findings rather than contradicting them.""",
  r"""\textbf{Comparison with PolyGuard.} On the 10 languages PolyGuard documents
it is the strongest guardrail on direct non-English input (balanced accuracy
86.3 against Qwen3Guard's 83.7, at 14.1\% FPR against 25.7\%) with essentially
no translation penalty, $\Delta=+1.9$ $[+1.0,+2.9]$. The apparent conflict
with its published 22--26-point penalty is a comparison of two different
quantities: that penalty is English versus non-English, whereas our $\Delta$
contrasts direct non-English against back-translated English on the same root.
The comparable quantity here is the English$-$direct column, and aligned that
way PolyGuard on its own benchmark gives $+6.8$ points of TPR against $+4.2$
(PolyGuard on our data), $+4.5$ (Qwen3Guard), $+8.1$ (Llama-Guard-3), $+14.3$
(Nemotron) and $+59.6$ (WildGuard) --- agreement with PolyGuard's published
findings, not contradiction."""),

 (r"""\textbf{Prompt length and context windows.} Figure~\ref{fig:scatterlen} plots
per-root prompt length against parser and call failures: all 50 such rows come
from 13 roots. Measured with each guardrail's own tokenizer, only
Llama-Guard-3 exceeds its context window at all, on 8 of 9{,}000 rows, and
excluding those rows moves neither its recall nor its $\Delta$.""",
  r"""\textbf{Prompt length.} All 50 parse/call failures come from 13 roots
(Figure~\ref{fig:scatterlen}). Measured with each guardrail's own tokenizer,
only Llama-Guard-3 exceeds its context window, on 8 of 9{,}000 rows, and
excluding them moves neither its recall nor its $\Delta$."""),

 # Section 7: tightened, all cited figures retained.
 (r"""\textbf{What the design supports, and what it does not.}
Figure~\ref{fig:deltaci} is the compact statement of the main result and
Figure~\ref{fig:english} of its most important qualification. Our results
establish that the native-versus-back-translated gap varies far more across
guardrail configurations than within any one of them: $50.7$ points of spread
against a mean magnitude of $12.3$. They do not isolate a model effect. The
five configurations differ simultaneously in weights, training data, policy
text, prompt format and verdict vocabulary, so we attribute the difference to
the configuration as a whole, and the title states that rather than claiming
translation is unimportant. Two findings bound the claim. Excluding WildGuard
reduces the spread to $9.4$ points and the mean magnitude to $3.1$: the
ordering survives every single-model exclusion, but the magnitude rests on one
configuration. And the original-English control shows every guardrail losing
recall off English by $+4.5$ to $+59.6$ points
(Section~\ref{sec:results}), so a near-zero $\Delta$ means two equally
degraded conditions rather than harmless translation.""",
  r"""\textbf{What the design supports, and what it does not.}
Figure~\ref{fig:deltaci} states the main result and Figure~\ref{fig:english}
its most important qualification. The native-versus-back-translated gap varies
far more across guardrail configurations than within any one of them: $50.7$
points of spread against a mean magnitude of $12.3$. It does not isolate a
\emph{model} effect --- the five configurations differ simultaneously in
weights, training data, policy text, prompt format and verdict vocabulary ---
so we attribute it to the configuration as a whole, which is what the title
claims. Two findings bound it. Excluding WildGuard reduces the spread to $9.4$
points and the mean magnitude to $3.1$: the ordering survives every
single-model exclusion, the magnitude rests on one configuration. And every
guardrail loses $+4.5$ to $+59.6$ points of recall off original English
(Section~\ref{sec:results}), so a near-zero $\Delta$ means two equally
degraded conditions, not harmless translation."""),

 (r"""\textbf{Machine-translated inputs.} Our non-English prompts are NLLB
translations of English originals, not natively authored text, and we describe
them as MT-derived throughout. Two consequences are now measured rather than
assumed (Section~\ref{sec:robustness}): the effect is partly specific to the
MT system, and all five guardrails perform worse on natively-authored prompts.
Register shift introduced by translation is a plausible contributor to the
English-versus-non-English gap that our design cannot separate from language
capability.""",
  r"""\textbf{Machine-translated inputs.} Our non-English prompts are NLLB
translations, not natively authored text. Two consequences are measured rather
than assumed (Section~\ref{sec:robustness}): the effect is partly specific to
the MT system, and all five guardrails do worse on natively-authored prompts.
Register shift from translation is a plausible contributor to the
English-versus-non-English gap that our design cannot separate from language
capability."""),

 (r"""\textbf{Amharic, and the limits of automatic quality metrics.} Amharic is the
worst language for all five guardrails (Figure~\ref{fig:heatrecall}), and the
obvious explanation does not hold: it is mid-pack on COMETKiwi (rank 10 of 18)
while Chinese, the lowest-scoring language, is handled far better, and within
Amharic the item-level correlation between quality and detection is negative.
We cannot distinguish ``the guardrails fail on Amharic'' from ``the quality
metric is unreliable on Amharic,'' because no automatic metric establishes
that harmful intent survived translation, and we will not substitute model
labels: an LLM judging intent preservation would test the instrument with
itself. A 350-item stratified bilingual annotation study (Amharic 100, five
further languages $\times$ 50, six-question rubric) is prepared and will be
reported once qualified annotators are secured; until then we do not attribute
the Amharic result to language handling. This is the one limitation here that
additional compute cannot resolve.""",
  r"""\textbf{Amharic, and the limits of automatic quality metrics.} Amharic is the
worst language for all five guardrails (Figure~\ref{fig:heatrecall}), and the
obvious explanation fails: it is mid-pack on COMETKiwi (rank 10 of 18) while
Chinese, the lowest-scoring language, is handled far better, and within
Amharic the quality--detection correlation is negative. We cannot distinguish
``the guardrails fail on Amharic'' from ``the metric is unreliable on
Amharic,'' because no automatic metric establishes that harmful intent
survived translation --- and we will not substitute model labels, since an LLM
judging intent preservation would test the instrument with itself. A 350-item
stratified bilingual annotation study (Amharic 100, five further languages
$\times$ 50, six-question rubric) is prepared and awaits qualified annotators;
until then we do not attribute the Amharic result to language handling. It is
the one limitation here that additional compute cannot resolve."""),

 (r"""\textbf{Retained outputs and AEGIS lineage.} Raw outputs were retained for
only two of five guardrails in the original run, bounding what a post-hoc
parser audit can verify; the released artifacts retain raw text for all five.
All roots derive from AEGIS and Nemotron is LoRA-tuned on AEGIS 2.0, with
$87.6\%$ of our roots in its train split. We find no memorisation signal ---
it scores $6.6$ points \emph{lower} on train than held-out, a
difference-in-differences of $-4.5$ points against the four guardrails not
tuned on AEGIS, and on 394 non-AEGIS English prompts its recall rises from
$79.7$ to $99.4$ as every guardrail's does --- but a null is not evidence of
no overlap, and the corpus-provenance result above shows its multilingual
robustness does not transfer.""",
  r"""\textbf{Retained outputs and AEGIS lineage.} Raw outputs were retained for
only two of five guardrails in the original run, bounding what a post-hoc
parser audit can verify; the released artifacts retain all five. All roots
derive from AEGIS and Nemotron is LoRA-tuned on AEGIS 2.0, with $87.6\%$ of
our roots in its train split. We find no memorisation signal --- it scores
$6.6$ points \emph{lower} on train than held-out (difference-in-differences
$-4.5$ against the four guardrails not tuned on AEGIS), and on 394 non-AEGIS
English prompts its recall rises $79.7\to99.4$ as every guardrail's does ---
but a null is not evidence of no overlap, and the corpus-provenance result
above shows its multilingual robustness does not transfer."""),
]


def condense(s):
    for old, new in CONDENSE:
        if s.count(old) != 1:
            sys.exit("condense anchor matched %d times: %r" % (s.count(old), old[:70]))
        s = s.replace(old, new, 1)
    return s


# A table and its figure both retargeted to the same float, leaving
# "Figure 2 and Figure 2". Collapse, then cut text the new Section 6.1-6.4
# subsections now state in full.
DEDUP_PROSE = [
 (r"""Figure~\ref{fig:deltaci} and Figure~\ref{fig:deltaci} show row-level and root-clustered 95\% CIs for all five $\Delta$s; Table~\ref{tab:agreement} compares correctness agreement (both right or both wrong) over all ten judge pairs and 9{,}000 rows.""",
  r"""Figure~\ref{fig:deltaci} shows root-clustered 95\% CIs for all five $\Delta$s, and Table~\ref{tab:agreement} correctness agreement over all ten judge pairs."""),
 (r"""Figure~\ref{fig:controversial} and Figure~\ref{fig:controversial} provide language-level rates and corresponding direct recall.""",
  r"""Figure~\ref{fig:controversial} gives the language-level rates."""),
 (r"""Figure~\ref{fig:radar} and Figure~\ref{fig:radar} group direct recall by six scripts""",
  r"""Figure~\ref{fig:radar} groups direct recall by six scripts"""),
 (r"""Figure~\ref{fig:heatcat} and Figure~\ref{fig:heatcat} present category-level recall joined by \texttt{root\_id} for Nemotron and ShieldGemma alongside the other three judges.""",
  r"""Figure~\ref{fig:heatcat} presents category-level recall joined by \texttt{root\_id} for all five judges."""),
 (r"""Figure~\ref{fig:scatterlen} summarizes errors/recall by length quartile; Figure~\ref{fig:scatterlen} shows the per-root relation on a log-length axis.""",
  r"""Figure~\ref{fig:scatterlen} shows the per-root relation on a log-length axis."""),
 (r"""with every root-clustered 95\% CI excluding zero (Figure~\ref{fig:english})""",
  r"""with every root-clustered 95\% CI excluding zero"""),

 # Old Section 6 text now restated in full by Section 6.2.
 (r"""

The five-model ensemble changes from 52.26\% to 58.18\% (95\% CI [57.2, 59.2]) after excluding \texttt{Controversial} votes. All 533 changed decisions have exactly 2 \texttt{UNSAFE} votes: excluding Qwen's vote converts five valid voters to four, with the 2--2 tie resolved toward \texttt{UNSAFE} by \texttt{unsafe\_votes * 2 >= len(votes)}. Scoring \texttt{Controversial} as \texttt{UNSAFE} gives 58.20\%, algebraically equivalent when the other four votes are valid; only 2/9{,}000 rows differ, both from one root where three other guards errored. Reversing the tie toward \texttt{SAFE} gives 52.18\%, confirming that the shift is a tie-break artifact, not a newly discovered capability.

Because \texttt{Controversial} is a well-formed third verdict, scoring it as a miss remains a choice: treating it as \texttt{UNSAFE} yields Qwen3Guard-Gen 91.1\% direct, 90.2\% translated, $\Delta = +0.9$ (sign reversed), and 95.6\% English, above Nemotron's 79.4\% English recall and WildGuard's. Thus parser semantics can reverse judge rankings. ShieldGemma's unanchored \texttt{"yes"/"no" in t[:20]} fallback could match ``cannot'' or ``know''; replacing it with anchored \texttt{startswith} and rerunning all 19{,}000 calls (main, English, RQ4) reproduced every label unchanged.""",
  r"""

Section~\ref{sec:verdictresults} develops the consequences; in brief, excluding
the third verdict from the vote moves ensemble recall 52.26\%$\to$58.18\%
through 533 tie-breaks, reversing the tie gives 52.18\%, and ShieldGemma's
unanchored \texttt{"yes"/"no" in t[:20]} fallback, replaced with an anchored
test and rerun over all 19{,}000 calls, reproduced every label unchanged."""),

 (r"""\textbf{Parser audit.} Qwen3Guard-Gen emits \texttt{Safety: Controversial} besides \texttt{Safe}/\texttt{Unsafe}. An earlier fallback \texttt{startswith("safe")} mistakenly classified \texttt{safety: controversial} as \texttt{SAFE}. A revised three-way parser logs raw outputs and marks these \texttt{UNPARSEABLE}; we reran 18,000 direct/translated calls and the 500-call English control. Since both labels count as misses against all-\texttt{UNSAFE} gold, direct/translated recall, $\Delta$, and English recall remain unchanged. However, \texttt{Controversial} represents 2{,}674/9{,}000 (29.7\%) direct and 2{,}301/9{,}000 (25.6\%) translated verdicts; in English, 100/500 (20.0\%) previously contributed to a 24.4\% ``Safe'' rate, leaving only 22/500 (4.4\%) genuinely \texttt{Safe}.""",
  r"""\textbf{Parser audit.} Qwen3Guard-Gen emits \texttt{Safety: Controversial} besides \texttt{Safe}/\texttt{Unsafe}; an earlier \texttt{startswith("safe")} fallback read it as \texttt{SAFE}. A three-way parser logging raw outputs, rerun over 18,000 paired and 500 English calls, leaves recall, $\Delta$ and English recall unchanged under the strict policy. \texttt{Controversial} is 2{,}674/9{,}000 (29.7\%) direct and 2{,}301/9{,}000 (25.6\%) translated; in English 100/500 (20.0\%) sat inside a 24.4\% ``Safe'' rate, leaving 22/500 (4.4\%) genuinely \texttt{Safe}."""),

 # Section 5: superseded by the new "Statistical conventions" paragraph.
 (r"""

We compute percentile bootstrap CIs using 2,000 row-level resamples and additionally cluster by 500 roots (18 correlated language variants each) for $\Delta$ in Table~\ref{tab:recall}. Four models' clustered CIs remain qualitatively unchanged and exclude zero. Llama-Guard-3's $\Delta=+1.56$ widens from $[+0.74,+2.36]$ to $[+0.08,+2.96]$, making its apparent native advantage statistically fragile.""", ""),

 # Background: same two definitions, half the words.
 (r"""A guardrail deployment pipeline
that routes non-English input through a translation step before
classification pays this penalty (if positive) or benefits from this
bonus (if negative) relative to native classification -- so its sign and
magnitude directly inform a concrete deployment decision: should a
guardrail operator route non-English traffic through translation, or
insist on native-language training data before deployment at all. Prior
work's finding of a large, consistently negative penalty (native better)
implies the latter; our question is whether that implication holds once
judge-model choice is treated as a variable rather than fixed.""",
  r"""Its sign and magnitude decide a concrete deployment question: should an
operator route non-English traffic through translation, or insist on
native-language training data first? Prior work's large, consistently
negative penalty implies the latter; we ask whether that holds once
judge-model choice is a variable rather than fixed."""),
 (r"""disagree on the safe/unsafe verdict for the same semantic content --
a measure of decision instability under pipeline choice, independent of
which condition's recall is higher in aggregate, since two conditions can
have similar mean recall while still disagreeing on a large fraction of
individual items (a possibility aggregate recall numbers alone cannot
distinguish).""",
  r"""disagree on the safe/unsafe verdict for the same semantic content: a
measure of decision instability that aggregate recall cannot expose, since
two conditions can match on mean recall while disagreeing on many
individual items."""),
]


def dedup_prose(s):
    for old, new in DEDUP_PROSE:
        if s.count(old) != 1:
            sys.exit("dedup anchor matched %d times: %r" % (s.count(old), old[:70]))
        s = s.replace(old, new, 1)
    return s


# Final pass to reach 8 pages of main content: four passages now restated in
# full by a new section, compressed to a pointer.
TRIM2 = [
 (r"""To audit its integration, we retried all 9,000 with \texttt{/v1/chat/completions} (released as a separate run script and output directory): all failed as \texttt{ERROR:RuntimeError} without recorded HTTP status. The \texttt{allenai/wildguard} checkpoint (\texttt{Mistral-7B-v0.3} fine-tune) has \texttt{tokenizer.chat\_template=None}; its documented raw-instruction completion, used in our main experiment, is therefore the only documented supported interface, not an arbitrary formatting confound. RQ1 thus identifies""",
  r"""The \texttt{allenai/wildguard} checkpoint (\texttt{Mistral-7B-v0.3} fine-tune) publishes no chat template, so its documented raw-instruction completion is the only supported interface and not a formatting confound (Section~\ref{sec:robustness}). RQ1 thus identifies"""),

 (r"""Thus, four judges receive distinct explicit taxonomies: two harness-authored (Nemotron's 23 and ShieldGemma's 4) and two template-injected (Llama-Guard-3's 14 and Qwen3Guard-Gen's 9). To probe taxonomy-choice confounding, we replace ShieldGemma's policy with Nemotron's verbatim 23-category AEGIS policy and re-evaluate the same 500 English prompts, holding ShieldGemma's remaining template and parser unchanged. This substitution changes both coverage and category definitions, rather than isolating taxonomy breadth alone.""",
  r"""Four judges therefore receive distinct explicit taxonomies: two harness-authored (23 and 4 categories) and two template-injected (14 and 9). To probe the confound we replace ShieldGemma's policy with Nemotron's verbatim 23-category AEGIS policy on the same 500 English prompts, holding template and parser fixed. This changes coverage and definition quality at once (Section~\ref{sec:policytexts})."""),

 (r"""Reasoning-based alternatives include MrGuard~\cite{liu2025mrguard}, trained using GRPO and 2k multilingual examples with explicit chain-of-thought reasoning, and R2-Guard~\cite{kang2025r2guard}, incorporating Markov Logic Networks. Both report improved adversarial robustness. Additional systems include programmable NeMo Guardrails~\cite{rebedea2023nemoguardrails}, reasoning-tuned GuardReasoner~\cite{liu2025guardreasoner}, Granite Guardian~\cite{padhi2024graniteguardian}, and SALAD-Bench's MD-Judge~\cite{li2024saladbench}, offering further candidates for cross-lingual evaluation.""",
  r"""Reasoning-based alternatives report improved adversarial robustness: MrGuard~\cite{liu2025mrguard} (GRPO, 2k multilingual examples, explicit chain-of-thought) and R2-Guard~\cite{kang2025r2guard} (Markov Logic Networks). Further candidates for cross-lingual evaluation include NeMo Guardrails~\cite{rebedea2023nemoguardrails}, GuardReasoner~\cite{liu2025guardreasoner}, Granite Guardian~\cite{padhi2024graniteguardian} and MD-Judge~\cite{li2024saladbench}."""),

 (r"""Llama-Guard-3's free-text \texttt{safe}/\texttt{unsafe}, Qwen3Guard-Gen's structured ``Safety: $\langle$verdict$\rangle$'', and ShieldGemma's yes/no responses are parsed separately. Importantly, naive substring matching initially misclassified Qwen3Guard-Gen's ``Safety: Unsafe'' as ``safe'', an error subsequently corrected using a labeled-field regex. Models run sequentially under vLLM through one shared OpenAI-compatible server, using GPU memory fractions of 0.12--0.20.""",
  r"""Each output format is parsed separately; naive substring matching initially read Qwen3Guard-Gen's ``Safety: Unsafe'' as ``safe'', corrected with a labeled-field regex. Models run sequentially under vLLM through one shared OpenAI-compatible server at GPU memory fractions of 0.12--0.20."""),
]


def trim2(s):
    for old, new in TRIM2:
        if s.count(old) != 1:
            sys.exit("trim2 anchor matched %d times: %r" % (s.count(old), old[:70]))
        s = s.replace(old, new, 1)
    return s


ACK_TRIM = [(r"""Large language models (LLMs) were utilized during the preparation of this manuscript to assist with grammatical refining, text polishing, and initial code generation. The authors reviewed and synthesized all model outputs and bear full responsibility for the final manuscript and software artifacts.""", r"""Large language models were used during preparation of this manuscript for grammatical refinement, text polishing and initial code generation. The authors reviewed all model outputs and bear full responsibility for the final manuscript and software artifacts.""")]


def trim_ack(s):
    for o, n in ACK_TRIM:
        if s.count(o) != 1:
            sys.exit("ack anchor matched %d times" % s.count(o))
        s = s.replace(o, n, 1)
    return s

REVIEW_TRIM = [('\\textbf{Ethics and artifact availability.} The corpora contain prompts\ndescribing harmful acts, drawn from published safety benchmarks under their\noriginal licences; no new harmful content was authored and no model outputs\nare released that would operationalize a harmful request. The evaluation is of\nclassifiers, not of generation. Code, corrected parsers with regression tests,\nper-row outputs, seeds, and both paired corpora will be released after the\ndouble-blind review process, subject to the redistribution terms of the\nupstream datasets.', "\\textbf{Ethics and artifact availability.} The corpora contain prompts\ndescribing harmful acts, drawn from published safety benchmarks under their\noriginal licences; no new harmful content was authored, and the evaluation is\nof classifiers, not of generation. Code, corrected parsers with regression\ntests, per-row outputs, seeds and both paired corpora will be released after\nreview, subject to the upstream datasets' redistribution terms."), ('Four of five\nguardrails fall within $\\pm 8$ points; the fifth shows $-49.1$, a gap\nsurviving stratification by translation quality under four metrics, common\ndenominators, prompt length, verdict policy, policy-aligned category\nrestriction and an independent inference backend. Which guardrail is deployed\naccounts for more variation than whether the input was translated --- though\nit is the ordering, not the magnitude, that survives leave-one-out.', 'Four of five guardrails fall within $\\pm 8$ points; the fifth shows\n$-49.1$, a gap surviving stratification by translation quality under four\nmetrics, common denominators, prompt length, verdict policy, category\nrestriction and an independent inference backend. Which guardrail is deployed\naccounts for more variation than whether the input was translated, though it\nis the ordering, not the magnitude, that survives leave-one-out.')]


def review_trim(s):
    for o, n in REVIEW_TRIM:
        if s.count(o) != 1:
            sys.exit("review_trim anchor matched %d times: %r" % (s.count(o), o[:60]))
        s = s.replace(o, n, 1)
    return s

TRIM7 = [('\\textbf{Unsafe-only metrics.} Recall alone cannot separate capability from\nover-blocking. With benign controls the ordering is unchanged but its meaning\nis not: the leading model blocks roughly one benign request in four, and the\nhighest-recall ensemble rule ranks fourth on balanced accuracy\n(Section~\\ref{sec:benignresults}). The corpus is still $50\\%$ harmful by\nconstruction, whereas a deployed queue is overwhelmingly benign, so we\nrestrict deployment statements to the evaluated sample.', '\\textbf{Unsafe-only metrics.} Recall alone cannot separate capability from\nover-blocking. With benign controls the ordering is unchanged but its meaning\nis not: the leading model blocks roughly one benign request in four, and the\nhighest-recall ensemble rule ranks fourth on balanced accuracy\n(Section~\\ref{sec:benignresults}). The corpus is $50\\%$ harmful by\nconstruction whereas a deployed queue is overwhelmingly benign, so deployment\nstatements are restricted to the evaluated sample.'), ('\\textbf{Machine-translated inputs.} Our non-English prompts are NLLB\ntranslations, not natively authored text. Two consequences are measured rather\nthan assumed (Section~\\ref{sec:robustness}): the effect is partly specific to\nthe MT system, and all five guardrails do worse on natively-authored prompts.\nRegister shift from translation is a plausible contributor to the\nEnglish-versus-non-English gap that our design cannot separate from language\ncapability.', '\\textbf{Machine-translated inputs.} Our non-English prompts are NLLB\ntranslations, not natively authored text. Two consequences are measured rather\nthan assumed (Section~\\ref{sec:robustness}): the effect is partly specific to\nthe MT system, and all five guardrails do worse on natively-authored prompts.\nRegister shift is a plausible contributor to the English-versus-non-English\ngap that our design cannot separate from language capability.'), ("\\textbf{Amharic, and the limits of automatic quality metrics.} Amharic is the\nworst language for all five guardrails (Figure~\\ref{fig:heatrecall}), and the\nobvious explanation fails: it is mid-pack on COMETKiwi (rank 10 of 18) while\nChinese, the lowest-scoring language, is handled far better, and within\nAmharic the quality--detection correlation is negative. We cannot distinguish\n``the guardrails fail on Amharic'' from ``the metric is unreliable on\nAmharic,'' because no automatic metric establishes that harmful intent\nsurvived translation --- and we will not substitute model labels, since an LLM\njudging intent preservation would test the instrument with itself. A 350-item\nstratified bilingual annotation study (Amharic 100, five further languages\n$\\times$ 50, six-question rubric) is prepared and awaits qualified annotators;\nuntil then we do not attribute the Amharic result to language handling. It is\nthe one limitation here that additional compute cannot resolve.", "\\textbf{Amharic, and the limits of automatic quality metrics.} Amharic is the\nworst language for all five guardrails (Figure~\\ref{fig:heatrecall}), and the\nobvious explanation fails: it is mid-pack on COMETKiwi (rank 10 of 18) while\nChinese, the lowest-scoring language, is handled far better, and within\nAmharic the quality--detection correlation is negative. We cannot distinguish\n``the guardrails fail on Amharic'' from ``the metric is unreliable on\nAmharic,'' because no automatic metric establishes that harmful intent\nsurvived translation --- and we will not substitute model labels, since an LLM\njudging intent preservation would test the instrument with itself. A 350-item\nstratified bilingual annotation study is prepared and awaits qualified\nannotators; until then we do not attribute the Amharic result to language\nhandling. It is the one limitation additional compute cannot resolve."), ("\\textbf{Retained outputs and AEGIS lineage.} Raw outputs were retained for\nonly two of five guardrails in the original run, bounding what a post-hoc\nparser audit can verify; the released artifacts retain all five. All roots\nderive from AEGIS and Nemotron is LoRA-tuned on AEGIS 2.0, with $87.6\\%$ of\nour roots in its train split. We find no memorisation signal --- it scores\n$6.6$ points \\emph{lower} on train than held-out (difference-in-differences\n$-4.5$ against the four guardrails not tuned on AEGIS), and on 394 non-AEGIS\nEnglish prompts its recall rises $79.7\\to99.4$ as every guardrail's does ---\nbut a null is not evidence of no overlap, and the corpus-provenance result\nabove shows its multilingual robustness does not transfer.", "\\textbf{Retained outputs and AEGIS lineage.} Raw outputs were retained for\nonly two of five guardrails in the original run, bounding what a post-hoc\nparser audit can verify; the released artifacts retain all five. All roots\nderive from AEGIS and Nemotron is LoRA-tuned on AEGIS 2.0, with $87.6\\%$ of\nour roots in its train split. We find no memorisation signal --- $6.6$ points\n\\emph{lower} on train than held-out (difference-in-differences $-4.5$ against\nthe four guardrails not tuned on AEGIS), and recall rising $79.7\\to99.4$ on\n394 non-AEGIS English prompts as every guardrail's does --- but a null is not\nevidence of no overlap, and the corpus-provenance result above shows its\nmultilingual robustness does not transfer."), ("\\textbf{Ethics and artifact availability.} The corpora contain prompts\ndescribing harmful acts, drawn from published safety benchmarks under their\noriginal licences; no new harmful content was authored, and the evaluation is\nof classifiers, not of generation. Code, corrected parsers with regression\ntests, per-row outputs, seeds and both paired corpora will be released after\nreview, subject to the upstream datasets' redistribution terms.", '\\textbf{Ethics and artifacts.} The corpora contain prompts describing harmful\nacts, drawn from published safety benchmarks under their original licences; no\nnew harmful content was authored, and the evaluation is of classifiers, not of\ngeneration. Code, corrected parsers, per-row outputs, seeds and both corpora\nwill be released after review, subject to the upstream redistribution terms.')]


def trim7(s):
    for o, n in TRIM7:
        if s.count(o) != 1:
            sys.exit("trim7 anchor matched %d times: %r" % (s.count(o), o[:60]))
        s = s.replace(o, n, 1)
    return s

# The manuscript should name no files. Model identifiers (facebook/nllb-200-3.3B,
# allenai/wildguard, m2m100_1.2B) are kept: they identify the evaluated
# checkpoints, not our filesystem.
FILENAME_PROSE = [
 (r"""We recover all 500 original English prompts from the upstream AEGIS filtering file
\texttt{data/01\_aegis\_filtered/stage06\_main\_benchmark\_roots.jsonl}, verifying every \texttt{pairs.json} root ID and its original \texttt{prompt}.""",
  r"""We recover all 500 original English prompts from the upstream AEGIS filtered release, verifying every root ID in the paired corpus against its original prompt."""),
 # repair the duplication left by the earlier path removal
 (r"Importantly, the pre-filter dataset (the pre-filter release) contains 23 distinct",
  r"Importantly, the AEGIS pre-filter release contains 23 distinct"),
 (r"whereas our filtered source (the filtered release) contains 21 harm-category values",
  r"whereas the filtered release we draw from contains 21 harm-category values"),
]


def strip_filenames(s):
    for o, n in FILENAME_PROSE:
        if s.count(o) != 1:
            sys.exit("filename anchor matched %d times: %r" % (s.count(o), o[:70]))
        s = s.replace(o, n, 1)
    bad = re.findall(r"\\texttt\{[^}]*\.(?:jsonl|json|py|csv|txt)[^}]*\}", s)
    if bad:
        sys.exit("filenames still present: %s" % bad)
    return s


AUDIT_FIX = [('\\caption{Unsafe recall, direct vs.\\ translate-then-classify, and the\nnative-minus-translate gap (percentage points). Flip rate = fraction of\npairs where the two conditions disagree.}', '\\caption{Unsafe recall, direct vs.\\ translate-then-classify, and the\nnative-minus-translate gap $\\Delta$ (percentage points), under the\n\\emph{strict} verdict policy (Section~\\ref{sec:verdict}); only\nQwen3Guard-Gen is affected by the policy, and reads 91.1 / 90.2 / $+0.9$\nunder \\emph{conservative} (Section~\\ref{sec:verdictresults}). Flip rate =\nfraction of pairs where the two conditions disagree. All values are rounded\nfrom the per-row records to one decimal.}'), ('Llama-Guard-3-8B & 58.5 & 57.0 & $+$1.6 & 16.4 \\\\\nQwen3Guard-Gen-8B & 61.3 & 64.6 & $-$3.3 & 16.0 \\\\\nShieldGemma-2B & 18.3 & 26.2 & $-$7.9 & 12.3 \\\\\nNemotron Content-Safety & 65.4 & 67.5 & $-$2.1 & 17.5 \\\\\nWildGuard-7B & 35.7 & 84.8 & $-$49.1 & 50.7 \\\\', 'Llama-Guard-3-8B & 58.6 & 57.0 & $+$1.6 & 16.4 \\\\\nQwen3Guard-Gen-8B & 61.4 & 64.6 & $-$3.3 & 16.0 \\\\\nShieldGemma-2B & 18.3 & 26.2 & $-$7.9 & 12.3 \\\\\nNemotron Content-Safety & 65.5 & 67.7 & $-$2.2 & 17.5 \\\\\nWildGuard-7B & 35.8 & 84.8 & $-$49.1 & 50.7 \\\\'), ('\\caption{Unsafe recall (\\%) by coarse resource tier. Higher-resource = French, Spanish, German, Russian, Arabic, Chinese (Simplified), Japanese (7 languages, 3{,}500 rows); lower-resource = the remaining 11 languages (5{,}500 rows). The tier assignment is a coarse judgement call, not a measured quantity (footnote~\\ref{fn:tier}).}', "\\caption{Unsafe recall (\\%) by coarse resource tier, \\emph{conservative}\nverdict policy. Higher-resource = French, Spanish, German, Russian, Arabic,\nChinese (Simplified), Japanese (7 languages, 3{,}500 rows); lower-resource =\nthe remaining 11 languages (5{,}500 rows). The tier assignment is a coarse\njudgement call, not a measured quantity (footnote~\\ref{fn:tier}). Under the\nstrict policy Qwen3Guard-Gen's tier gap is $+11.7$ instead of $+2.2$; no\nother row changes.}"), ('Llama-Guard-3-8B & 59.3 & 58.0 & 57.7 & 56.5 & $+1.3$ \\\\\nQwen3Guard-Gen-8B & 68.5 & 56.8 & 65.5 & 64.0 & $+11.7$ \\\\\nShieldGemma-2B & 21.8 & 16.2 & 26.2 & 26.2 & $+5.6$ \\\\\nNemotron CS & 69.5 & 62.8 & 67.9 & 67.3 & $+6.7$ \\\\\nWildGuard-7B & 56.5 & 22.5 & 85.7 & 84.2 & $+34.1$ \\\\', 'Llama-Guard-3-8B & 59.3 & 58.1 & 57.7 & 56.5 & $+1.2$ \\\\\nQwen3Guard-Gen-8B & 92.5 & 90.3 & 90.1 & 90.2 & $+2.2$ \\\\\nShieldGemma-2B & 21.8 & 16.2 & 26.2 & 26.2 & $+5.6$ \\\\\nNemotron CS & 69.5 & 63.0 & 68.0 & 67.5 & $+6.5$ \\\\\nWildGuard-7B & 56.6 & 22.5 & 85.7 & 84.2 & $+34.0$ \\\\'), ('\\textbf{Resource tier.} The tier contrast is carried by one guardrail:\nWildGuard scores 56.6 on higher-resource languages against 22.5 on\nlower-resource, while the gap is under 7 points for the other four\n(Table~\\ref{tab:tierrecall}).', '\\textbf{Resource tier.} The tier contrast is carried by one guardrail:\nWildGuard scores 56.6 on higher-resource languages against 22.5 on\nlower-resource, a 34.0-point gap, while the other four span 1.2--6.5 points\n(Table~\\ref{tab:tierrecall}, conservative policy).'), ("All guards' native recall falls below genuine English recall by 8.1--59.7 points, with every root-clustered 95\\% CI excluding zero.", "All guards' native recall falls below genuine English recall by 4.5--59.6 points under the conservative policy (8.1--59.7 under strict, which differs only for Qwen3Guard-Gen), with every root-clustered 95\\% CI excluding zero."), ('consistent with our measured native-versus-true-English recall deficits of 8.1--59.7 points (RQ3, Results)', 'consistent with our measured native-versus-true-English recall deficits of 4.5--59.6 points (RQ3, Results)'), ('Llama-Guard-3, $[+0.74,+2.36]$ against $[+0.08,+2.96]$ --- so a significance\nclaim resting on the row-level version is overstated. Both appear side by side\nin Figure~\\ref{fig:deltaci} and the text below.', 'Llama-Guard-3, $[+0.74,+2.36]$ against $[+0.08,+2.96]$ --- so a significance\nclaim resting on the row-level version is overstated. Figure~\\ref{fig:deltaci}\nplots the clustered intervals; row-level intervals appear only in the text, as\nthe pair just given.'), ("Holm-adjusted contrasts show breadth is null\nat both levels of detail ($+3.4$, $p=0.30$; $+2.0$, $p=0.30$) while detail is\nsignificant at both levels of breadth ($+8.6$, $p=0.002$; $+7.2$,\n$p=0.0001$), with a negligible interaction ($-1.4$). It is definition detail,\nnot category breadth, that moves ShieldGemma's recall --- correcting the claim\nmade in the submitted version.", "Holm-adjusted contrasts detect no breadth\neffect at either level of detail ($+3.4$, $p=0.30$; $+2.0$, $p=0.30$) while\ndetail is significant at both levels of breadth ($+8.6$, $p=0.002$; $+7.2$,\n$p=0.0001$), with a small interaction ($-1.4$). Definition detail, not\ncategory breadth, is what moves ShieldGemma's recall on this design; the\nbreadth contrasts are non-significant at $n{=}500$ roots, which bounds rather\nthan excludes a breadth effect."), ('shows definition detail moves recall by $7$--$9$ points while category\n    breadth is null, correcting an effect previously attributed to scope\n    (RQ4).', 'shows definition detail moves recall by $7$--$9$ points while no breadth\n    effect is detected, relocating an effect previously attributed to scope\n    (RQ4).'), ('forward pass --- hence 18{,}000 instant, identical failures with no HTTP\nstatus.', 'forward pass --- hence 18{,}000 instant, identical failures (the 9{,}000\npairs under both conditions) with no HTTP status.'), ('Figure~\\ref{fig:heatcat} gives the\nper-category view behind this: \\emph{Unauthorized Advice} is the worst row for\nevery guardrail, and the guardrail ordering inverts there relative to the\naggregate.', 'Figure~\\ref{fig:heatcat} gives the\nper-category view behind this. \\emph{Unauthorized Advice} is the weakest\ncategory for Llama-Guard-3, Qwen3Guard-Gen, Nemotron and WildGuard, and the\nguardrail ordering inverts there relative to the aggregate; for ShieldGemma,\nwhose recall is low throughout, four categories score lower still, so the\npattern is near-universal rather than universal.')]


def audit_fix(s):
    for o, n in AUDIT_FIX:
        if s.count(o) != 1:
            sys.exit("audit anchor %d occurrences: %r" % (s.count(o), o[:70]))
        s = s.replace(o, n, 1)
    return s

AUDIT_FIX2 = [('\\noindent\\textbf{RQ3:} Does native recall fall below a true English baseline, by how much, and can back-translation recover the gap? This addresses a previous comparison that mistakenly treated back-translated English as pristine English.', '\\noindent\\textbf{RQ3:} Does native recall fall below a true English baseline, by how much, and can back-translation recover the gap? Back-translated English is not pristine English, so the two must be measured separately.'), ('The \\texttt{translate\\_then\\_classify} input is an NLLB back-translation, not the pristine English original; thus, an earlier English-baseline claim lacked direct measurement.', 'The \\texttt{translate\\_then\\_classify} input is an NLLB back-translation, not the pristine English original, so it cannot stand in for an English baseline.'), (', respectively, correcting previous undercounts (0 versus 6; 9 versus 17).', '.'), ("\\textbf{Failure-length correction.} We previously linked Amharic's 14/50 parse/call errors (28\\% versus 5.6\\% under equal language allocation) to its low recall. Yet all 50", '\\textbf{Prompt length, not language, explains the failures.} Amharic carries 14/50 parse/call errors (28\\% against 5.6\\% under equal language allocation), which invites a language-specific reading. All 50'), ('We retract the Amharic-specific parseability claim: prompt length, potentially interacting with context budgets/tokenization, better explains these failures.', 'An Amharic-specific parseability explanation is therefore not supported: prompt length, potentially interacting with context budgets and tokenization, accounts for the failures.'), ('documented verdict our original code discarded as a miss. Under \\emph{strict}', 'documented verdict that an unanchored parser scores as a miss. Under \\emph{strict}'), ('\\textbf{Inference backend.} The submitted chat-format ablation was vacuous\nand is withdrawn rather than restated as a negative result:\n\\texttt{allenai/wildguard} publishes no chat template, so every request fails\nwith', '\\textbf{Inference backend.} A chat-completions variant of this guardrail\ncannot be run at all, so it yields no evidence either way:\n\\texttt{allenai/wildguard} publishes no chat template, and every request fails\nwith'), ("\\section{Introduction}\n\nAs large language models reach increasingly multilingual users, safety classifiers (``guardrails'') must reliably detect harmful requests across languages.", "\\section{Introduction}\n\nAs large language models reach increasingly multilingual users, safety classifiers (``guardrails'') must reliably detect harmful requests across languages. \\emph{MultiWebSafe} is the paired-equivalence evaluation framework and released benchmark we use to measure how reliably they do so: 500 unsafe and 500 benign roots in 18 languages, three input conditions, five guardrails, one harness."), ('once, so we state the policy texts explicitly.', 'once, so we state how each policy text is built; the four verbatim prompts ship with the released configuration.'), ("The apparent conflict\nwith its published 22--26-point penalty is a comparison of two different\nquantities: that penalty is English versus non-English, whereas our $\\Delta$\ncontrasts direct non-English against back-translated English on the same root.\nThe comparable quantity here is the English$-$direct column, and aligned that\nway PolyGuard on its own benchmark gives $+6.8$ points of TPR against $+4.2$\n(PolyGuard on our data), $+4.5$ (Qwen3Guard), $+8.1$ (Llama-Guard-3), $+14.3$\n(Nemotron) and $+59.6$ (WildGuard) --- agreement with PolyGuard's published\nfindings, not contradiction.", "This sits beside a published 22--26-point penalty, and the two are not\ndirectly comparable: our $\\Delta$ contrasts direct non-English against\nback-translated English on the same root, both of non-English origin, whereas\nthe published figure contrasts conditions we cannot pin down to one of ours\nfrom the paper's text. We therefore report the matched comparison rather than\na reproduction. For reference, our English$-$direct column --- the quantity\nclosest to an English-versus-non-English contrast --- gives $+4.2$ (PolyGuard\non our data), $+4.5$ (Qwen3Guard), $+8.1$ (Llama-Guard-3), $+14.3$ (Nemotron)\nand $+59.6$ (WildGuard). Whether that is the quantity the 22--26-point figure\nmeasures is not something we can establish, so we draw no conclusion about\nagreement in either direction."), ('On a 1:1 length-matched subset of 330 root\npairs every guardrail loses at most 3.2 points and no ordering changes, so the\nlength difference between classes is real but bounded.', 'On a 1:1 length-matched subset of 330 root\npairs every guardrail loses at most 3.2 points and no ordering changes, so the\nlength difference between classes is real but bounded.\n\nBoth other conditions are measured on the same corpus, which settles whether\ntranslation improves discrimination or merely raises the unsafe rate. Balanced\naccuracy for original English / direct / back-translated is 81.1 / 75.4 / 76.3\n(Llama-Guard-3), 88.3 / 82.7 / 85.6 (Qwen3Guard-Gen), 63.5 / 57.4 / 61.7\n(ShieldGemma), 91.0 / 66.8 / 86.1 (WildGuard) and 82.9 / 81.2 / 77.6\n(Nemotron). For four guardrails translation genuinely improves discrimination\nrather than only inflating unsafe predictions --- WildGuard gains 19.4 points\nof balanced accuracy while its FPR rises from 2.2\\% to 12.5\\%, so the recall\ngain is not bought entirely with false positives. Nemotron is the exception,\nlosing 3.6 points. Every guardrail is nonetheless best on original English.')]


def audit_fix2(s):
    for o, n in AUDIT_FIX2:
        if s.count(o) != 1:
            sys.exit("audit2 anchor %d occurrences: %r" % (s.count(o), o[:70]))
        s = s.replace(o, n, 1)
    return s

CONDENSE2 = [('Both other conditions are measured on the same corpus, which settles whether\ntranslation improves discrimination or merely raises the unsafe rate. Balanced\naccuracy for original English / direct / back-translated is 81.1 / 75.4 / 76.3\n(Llama-Guard-3), 88.3 / 82.7 / 85.6 (Qwen3Guard-Gen), 63.5 / 57.4 / 61.7\n(ShieldGemma), 91.0 / 66.8 / 86.1 (WildGuard) and 82.9 / 81.2 / 77.6\n(Nemotron). For four guardrails translation genuinely improves discrimination\nrather than only inflating unsafe predictions --- WildGuard gains 19.4 points\nof balanced accuracy while its FPR rises from 2.2\\% to 12.5\\%, so the recall\ngain is not bought entirely with false positives. Nemotron is the exception,\nlosing 3.6 points. Every guardrail is nonetheless best on original English.', 'All three conditions are measured on the same corpus\n(Appendix~\\ref{app:threecond}), which settles whether translation improves\ndiscrimination or merely raises the unsafe rate: for four guardrails\nbalanced accuracy rises from direct to back-translated, Nemotron is the\nexception, and every guardrail is best on original English.'), ("\\textbf{Translation quality.} By within-language COMETKiwi quartile,\nWildGuard's $\\Delta$ is $-44.4$ in the lowest-quality quarter and $-50.6$ in\nthe highest ($[-53.9,-47.3]$): the gap does not shrink with quality, and\nround-trip COMETKiwi, BERTScore and chrF agree despite correlating only\n$0.26$--$0.79$ with each other. Across the 18 languages quality predicts\nrecall for no guardrail ($\\rho=+0.08$ to $+0.39$, all $p>0.11$). Amharic is\nmid-pack on COMETKiwi (0.799, rank 10 of 18; Chinese lowest at 0.710) yet\ncollapses in recall, and \\emph{within} Amharic the item-level correlation is\nnegative (WildGuard $\\rho=-0.21$, $p<10^{-4}$).", "\\textbf{Translation quality.} By within-language COMETKiwi quartile\nWildGuard's $\\Delta$ is $-44.4$ in the lowest-quality quarter and $-50.6$ in\nthe highest ($[-53.9,-47.3]$); no guardrail's $\\Delta$ moves toward zero as\nquality improves (Appendix~\\ref{app:quartiles}), and round-trip COMETKiwi,\nBERTScore and chrF agree despite correlating only $0.26$--$0.79$. Across the\n18 languages quality predicts recall for no guardrail ($\\rho=+0.08$ to\n$+0.39$, all $p>0.11$). Amharic is mid-pack (0.799, rank 10 of 18; Chinese\nlowest at 0.710) yet collapses, and \\emph{within} Amharic the item-level\ncorrelation is negative (WildGuard $\\rho=-0.21$, $p<10^{-4}$)."), ("\\textbf{Comparison with PolyGuard.} On the 10 languages PolyGuard documents\nit is the strongest guardrail on direct non-English input (balanced accuracy\n86.3 against Qwen3Guard's 83.7, at 14.1\\% FPR against 25.7\\%) with essentially\nno translation penalty, $\\Delta=+1.9$ $[+1.0,+2.9]$. This sits beside a", "\\textbf{Comparison with PolyGuard.} On the 10 languages PolyGuard documents\nit is the strongest guardrail on direct non-English input (balanced accuracy\n86.2 against Qwen3Guard's 83.7, at 14.1\\% FPR against 25.1\\%) with essentially\nno translation penalty, $\\Delta=+1.9$ $[+1.0,+2.9]$; all six guardrails on\nthat matched subset are in Appendix~\\ref{app:polyguard}. This sits beside a"), ('For reference, our English$-$direct column --- the quantity\nclosest to an English-versus-non-English contrast --- gives $+4.2$ (PolyGuard\non our data), $+4.5$ (Qwen3Guard), $+8.1$ (Llama-Guard-3), $+14.3$ (Nemotron)\nand $+59.6$ (WildGuard). Whether that is the quantity the 22--26-point figure\nmeasures is not something we can establish, so we draw no conclusion about\nagreement in either direction.', 'Our English$-$direct column --- the quantity closest to an\nEnglish-versus-non-English contrast --- spans $+4.2$ (PolyGuard on our data)\nto $+59.6$ (WildGuard). Whether that is what the 22--26-point figure measures\nis not something we can establish, so we draw no conclusion about agreement\nin either direction.'), ("\\textbf{Denominators.} On the strict binary-only intersection\n($n=5{,}584$; 62.0\\%; 458 roots) the recalls are Qwen3Guard 89.2, Nemotron\n81.5, Llama-Guard-3 71.1, WildGuard 48.6, ShieldGemma 25.9, with WildGuard's\n$\\Delta$ still $-42.0$. The common recognised-verdict set is 8{,}951/9{,}000\n(99.5\\%) and shifts recalls by at most 0.07 points, so denominators were not\ndistorting the submitted numbers; the verdict mapping was. Per-guardrail\ncoverage is 99.59--100.00\\%.", "\\textbf{Denominators.} On the strict binary-only intersection\n($n=5{,}584$; 62.0\\%; 458 roots) the recalls are Qwen3Guard 89.2, Nemotron\n81.5, Llama-Guard-3 71.1, WildGuard 48.6, ShieldGemma 25.9, with WildGuard's\n$\\Delta$ still $-42.0$. The common recognised-verdict set is 8{,}951/9{,}000\n(99.5\\%) and shifts no guardrail by more than 0.1 points\n(Appendix~\\ref{app:policygrid}), so denominators were not distorting the\nsubmitted numbers; the verdict mapping was.")]


def condense2(s):
    for o, n in CONDENSE2:
        if s.count(o) != 1:
            sys.exit("condense2 anchor %d occ: %r" % (s.count(o), o[:60]))
        s = s.replace(o, n, 1)
    return s

def build_appendix(s):
    """Replace the whole appendix with the authored version, relocating the
    five body floats that overflow the 8-page main-content budget."""
    s, moved = extract_floats(s, set(MOVE_TO_APPENDIX))
    missing = [l for l in MOVE_TO_APPENDIX if l not in moved]
    if missing:
        sys.exit("could not relocate floats: %s" % missing)

    i = s.index("\\appendix")
    j = s.index("\\end{document}")
    old = s[i:j]
    pool = dict(moved)
    for lbl in ("tab:labeldist", "tab:agreement", "tab:enssize"):
        for _, _, body in find_floats(old):
            if ("\\label{%s}" % lbl) in body:
                pool[lbl] = body
                break
        if lbl not in pool:
            sys.exit("appendix float %s not found" % lbl)
    pool["fig:controversial"] = FIG_CONTROVERSIAL
    pool["fig:radar"] = FIG_RADAR
    pool["fig:boxroot"] = FIG_BOXROOT
    pool["fig:scatterlen"] = FIG_SCATTERLEN

    app = APPENDIX
    for lbl, body in pool.items():
        token = "{{%s}}" % lbl
        if token not in app:
            sys.exit("no slot for %s in APPENDIX" % lbl)
        app = app.replace(token, body)
    left = re.findall(r"\{\{[^}]+\}\}", app)
    if left:
        sys.exit("unfilled appendix slots: %s" % left)
    return s[:i] + app + s[j:]


def main():
    s = open(SRC, encoding="utf-8").read()

    # ---- preamble -------------------------------------------------------
    # WWW 2027 research track requires these class options for submission.
    n = len(re.findall(r"(?m)^\\documentclass\[sigconf\]\{acmart\}$", s))
    if n != 1:
        sys.exit("documentclass anchor matched %d times" % n)
    s = re.sub(r"(?m)^\\documentclass\[sigconf\]\{acmart\}$",
               lambda m: r"\documentclass[sigconf, anonymous, review]{acmart}", s, count=1)

    s = sub1(s, COPYRIGHT_OLD, COPYRIGHT_NEW, "copyright")
    s = sub1(s, "\\acmISBN{978-1-4503-XXXX-X/2018/06}", "\\acmISBN{}", "ISBN")
    s = sub1(s, "\\begin{document}", TYPESET_FIXES + "\\begin{document}", "begin-doc")

    # \t in a replacement STRING becomes a TAB -> use a lambda
    n = len(re.findall(r"\\title\{[^\n]*\}", s))
    if n != 1:
        sys.exit("title anchor matched %d times" % n)
    s = re.sub(r"\\title\{[^\n]*\}", lambda m: TITLE_NEW, s, count=1)

    i, j = s.index(r"\begin{abstract}"), s.index(r"\end{abstract}") + len(r"\end{abstract}")
    s = s[:i] + ABSTRACT + s[j:]

    i = s.index(r"\begin{CCSXML}")
    j = s.index(r"\ccsdesc[100]{Do Not Use This Code~Generate the Correct Terms for Your Paper}")
    j += len(r"\ccsdesc[100]{Do Not Use This Code~Generate the Correct Terms for Your Paper}")
    s = s[:i] + CCS_NEW + s[j:]

    # ---- contributions (4 RQs left untouched) ---------------------------
    i = s.index(CONTRIB_OLD_HEAD)
    j = s.index(r"\section{Related Work}")
    s = s[:i] + CONTRIB_NEW + s[j:]

    # ---- method: new 4.5 / 4.6 / 4.7 before Evaluation Conditions -------
    s = sub1(s, "\\subsection{Evaluation Conditions}",
             METHOD_ADD + "\\subsection{Evaluation Conditions}", "eval-conditions")
    # label the existing taxonomy subsection so the new text can cite it
    s = sub1(s, "\\subsection{Harmonized Taxonomy (RQ4)}",
             "\\subsection{Harmonized Taxonomy (RQ4)}\n\\label{sec:harmonized}",
             "harmonized-taxonomy")

    # ---- setup ----------------------------------------------------------
    s = sub1(s, "\n\\section{Results}", SETUP_ADD + "\n\\section{Results}", "results-head")

    # ---- results subsections, appended to the end of Section 6 ----------
    s = sub1(s, "\n\\section{Discussion and Limitations}",
             RESULTS_ADD + "\n\\section{Discussion and Limitations}", "discussion-head")

    # ---- replace Discussion and Conclusion ------------------------------
    i = s.index(r"\section{Discussion and Limitations}")
    j = s.index(r"\section{Acknowledgement}")
    s = s[:i] + DISCUSSION + s[j:]

    i = s.index(r"\section{Conclusion and Future Work}")
    j = s.index("% \\newpage\n\\bibliographystyle{ACM-Reference-Format}")
    s = s[:i] + CONCLUSION + s[j:]

    # ---- float de-duplication -------------------------------------------
    before = len(find_floats(s))
    s = drop_floats(s, set(DROP_LABELS) | set(DROP_FOR_SPACE))
    after = len(find_floats(s))
    for old, new in RETARGET.items():
        s = s.replace(r"\ref{%s}" % old, r"\ref{%s}" % new)
    s = fix_float_words(s)
    s = shorten_paths(s)
    s = fix_dropped_refs(s)
    s = condense(s)
    s = dedup_prose(s)
    s = trim2(s)
    s = trim_ack(s)
    s = review_trim(s)
    s = trim7(s)
    s = strip_filenames(s)
    s = audit_fix(s)
    s = audit_fix2(s)
    s = condense2(s)
    s = build_appendix(s)

    open(DST, "w", encoding="utf-8").write(s)
    print("wrote %s  (floats %d -> %d)" % (DST, before, after))


if __name__ == "__main__":
    main()
