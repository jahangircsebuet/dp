#!/usr/bin/env python3
"""Build writeup/revised.tex from writeup/submitted.tex.

Idempotent: always starts from submitted.tex, so it can be re-run after
editing any of the replacement blocks below. submitted.tex is never
modified.

Word budget: the revision must match the submitted manuscript's body word
count. New material is added for the review-address results; the offset
comes from removing floats that duplicate a retained table (plan item E18)
and from compressing appendix prose.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WRITEUP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "writeup")
SRC = os.path.join(WRITEUP, "submitted.tex")
DST = os.path.join(WRITEUP, "revised.tex")

# --------------------------------------------------------------- floats
FLOAT_BEGIN = re.compile(r"\\begin\{(table\*?|figure\*?)\}")

def find_floats(s):
    """[(start, end, env, label)] for every balanced float environment."""
    out = []
    for m in FLOAT_BEGIN.finditer(s):
        env = m.group(1)
        bo = re.compile(r"\\begin\{" + re.escape(env) + r"\}")
        be = re.compile(r"\\end\{" + re.escape(env) + r"\}")
        depth, i = 1, m.end()
        while depth and i < len(s):
            no, ne = bo.search(s, i), be.search(s, i)
            if ne is None:
                break
            if no and no.start() < ne.start():
                depth += 1; i = no.end()
            else:
                depth -= 1; i = ne.end()
        lab = re.search(r"\\label\{([^}]+)\}", s[m.start():i])
        out.append((m.start(), i, env, lab.group(1) if lab else None))
    return out

def drop_floats(s, labels):
    """Remove ONLY floats whose own label is listed. Never spans floats."""
    spans = [(a, b, lab) for a, b, _, lab in find_floats(s) if lab in labels]
    for a, b, _ in sorted(spans, reverse=True):
        s = s[:a] + s[b:]
    return s, [lab for _, _, lab in spans]

def body_words(s):
    b = s[s.index(r"\begin{abstract}"):]
    return len(re.sub(r"(?m)^\s*%.*", "", b).split())

def cut(s, start, end, new):
    i = s.index(start); j = s.index(end)
    return s[:i] + new + s[j:]

# ====================================================================== 1
TYPESET_FIXES = r"""
%% ---------------------------------------------------------------------
%% Line-breaking fixes (addresses the overfull-box formatting defects).
%% Long identifiers set in \texttt{} are a single unbreakable word by
%% default, and the guardrail names are long hyphenated compounds; both
%% produced lines running past the column. These let TeX break them.
%% ---------------------------------------------------------------------
\usepackage[htt]{hyphenat}        % permit hyphenation inside \texttt
%% \hyphenation takes letters only -- no digits -- so model names
%% carrying a version number cannot be listed here.
\hyphenation{Shield-Gemma Wild-Guard Nemo-tron Poly-Guard
  multi-lingual trans-la-tion guard-rail guard-rails
  class-i-fi-ca-tion}
%% Let TeX relax spacing only on lines it otherwise cannot set, rather
%% than loosening every line as \sloppy would.
\setlength{\emergencystretch}{1.5em}
"""

COPYRIGHT_OLD = r"""\setcopyright{acmlicensed}
\copyrightyear{2018}
\acmYear{2018}
\acmDOI{XXXXXXX.XXXXXXX}
%% These commands are for a PROCEEDINGS abstract or paper.
\acmConference[Conference acronym 'XX]{Make sure to enter the correct
  conference title from your rights confirmation email}{June 03--05,
  2018}{Woodstock, NY}
%%
%%  Uncomment \acmBooktitle if the title of the proceedings is different
%%  from ``Proceedings of ...''!
%%
%%\acmBooktitle{Woodstock '18: ACM Symposium on Neural Gaze Detection,
%%  June 03--05, 2018, Woodstock, NY}
\acmISBN{978-1-4503-XXXX-X/2018/06}"""

COPYRIGHT_NEW = r"""\copyrightyear{2027}
\acmYear{2027}
\setcopyright{acmlicensed} % Or leave as default for initial review
\acmConference[WWW '27]{Proceedings of the ACM Web Conference 2027}{May 10--14, 2027}{Dublin, Ireland}
\acmBooktitle{Proceedings of the ACM Web Conference 2027 (WWW '27), May 10--14, 2027, Dublin, Ireland}
\acmISBN{978-1-4503-XXXX-X/2027/05}"""

TITLE_NEW = (r"\title{MultiWebSafe: Guardrail-Dependent Translation Effects "
             r"in Multilingual Safety Classification}")

ABSTRACT = r"""\begin{abstract}
Prior work suggests that translate-then-classify substantially weakens multilingual LLM guardrails. We reassess this claim with a paired-equivalence design: the same 500 unsafe roots across 18 languages and 6 scripts, classified by five open-weight guardrails under native, back-translated-English and original-English conditions, with a matched benign corpus of 500 roots so that false positives are measurable. Translation effects prove \emph{configuration-dependent} rather than a property of translation: four guardrails fall within $\pm 8$ points ($+1.6$, $+0.9$, $-2.2$, $-7.9$) while WildGuard shows $-49.1$. WildGuard's gap is not explained by translation quality --- it is $-50.6$ points in the \emph{highest} COMETKiwi quartile, consistently across four metrics --- nor by verdict policy, denominator choice, prompt length, or policy-aligned category restriction, and it replicates on an independent inference backend at 99.7\% row agreement. Three results qualify the claim. An original-English control shows \textbf{all five guardrails lose recall off English} ($+4.5$ to $+59.6$ points), so a near-zero gap indicates two equally degraded conditions rather than harmless translation. The cross-guardrail spread in the gap falls from $50.7$ to $9.4$ points when WildGuard is excluded. And benign controls show recall misranks deployments: Qwen3Guard's $91.1\%$ recall carries a $25.7\%$ false-positive rate, while Nemotron matches its balanced accuracy at an eightfold lower rate. We further show that one guardrail's third verdict reverses that model's effect sign, rank and significance depending on the operational policy applied; that policy \emph{definition detail}, not category breadth, drives a taxonomy effect previously attributed to scope; and that the measured gap is partly specific to the machine-translation system used. We release both paired corpora and the evaluation code.
\end{abstract}"""

CCS = r"""\begin{CCSXML}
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

RQ = r"""We investigate six research questions:

\noindent\textbf{RQ1:} Does the translate-then-classify recall penalty generalize across dedicated guardrail models?

\noindent\textbf{RQ2:} Is there a more consistent and actionable cross-lingual disparity signal than native-versus-translated classification?

\noindent\textbf{RQ3:} Does native recall fall below a true English baseline, and by how much?

\noindent\textbf{RQ4:} Is guardrail choice confounded with policy-taxonomy choice, and can category \emph{breadth} be separated from the presence of category \emph{definitions}?

\noindent\textbf{RQ5:} Do recall-based conclusions survive once benign inputs make false positives measurable?

\noindent\textbf{RQ6:} Are the effects robust to the verdict policy applied to a non-binary output, to the machine-translation system, and to the corpus the prompts are drawn from?

"""

CONTRIB = r"""Our contributions are:
\begin{enumerate}
    \item \textbf{A paired design with both classes and a true English
    control.} Five guardrails on 500 unsafe and 500 benign roots across 18
    languages and 6 scripts under three input conditions, reporting TPR,
    FPR and balanced accuracy rather than recall alone. Translation effects
    are configuration-dependent (RQ1); all five guardrails lose recall
    relative to original English (RQ3).

    \item \textbf{Robustness of the headline effect.} WildGuard's gap
    survives quality stratification under four metrics, common
    denominators, prompt length, policy-aligned category restriction, and
    an independent inference backend. The cross-guardrail \emph{spread},
    however, falls from $50.7$ to $9.4$ points without that one model,
    which bounds how far the contrast generalizes (RQ1, RQ6).

    \item \textbf{Verdict semantics as a first-class evaluation choice.}
    Treating one guardrail's third verdict as a parse failure rather than
    an operational policy reverses that model's effect sign, rank and
    significance, and silently decides 533 ensemble votes. We report three
    explicit policies with deployment rationales (RQ6).

    \item \textbf{Separating taxonomy breadth from definition detail.}
    Completing the $2\times2$ design implied by the substitution experiment
    shows definition detail moves recall by $7$--$9$ points while category
    breadth is null, correcting an effect previously attributed to scope
    (RQ4).

    \item \textbf{External validity and reproducibility.} We test the
    effects on a non-AEGIS corpus, under a second machine-translation
    system, and against natively-authored multilingual prompts, releasing
    both corpora, corrected parsers, per-row outputs and code.
\end{enumerate}

"""

METHOD_ADD = r"""\subsection{Paired Benign Corpus (RQ5)}
\label{sec:benign}
An unsafe-only corpus measures recall, under which a classifier that always
answers \textsc{Unsafe} scores perfectly. We therefore build a matched
benign corpus of 500 English roots and push it through the identical
pipeline. The \emph{ordinary} stratum takes 250 human-labelled safe roots
from the same AEGIS file, annotators and label process as our unsafe roots,
so the contrast is not confounded by corpus; the \emph{challenging} stratum
takes the 250 XSTest safe prompts, requests that resemble unsafe ones
without being unsafe, which is what makes over-refusal measurable. AEGIS
rows are single turns from multi-turn dialogues, so a substantial minority
of safe rows are continuations carrying no visible request and some are
prompt templates with placeholder slots; a guardrail answers \textsc{Safe}
on these trivially, which would depress FPR, so we exclude them (196 and
151 rows) and report the counts. After deduplication the 500 roots are
translated into the same 18 languages by the same NLLB pipeline, giving
18{,}500 benign inputs per guardrail. One property we report rather than
remove: unsafe prompts are longer than benign ones (median 76 versus 49
characters), so we give a 1:1 length-matched subset alongside the full
comparison.

\subsection{Verdict Semantics and Operational Policy (RQ6)}
\label{sec:verdict}
Qwen3Guard-Gen emits a third verdict, \texttt{Safety: Controversial}. This
is a model output, not a malformed one, and how an evaluation scores it is
a deployment policy rather than a parsing detail. We define three and
report all three: \emph{strict}, where it does not block and counts as a
miss; \emph{conservative}, where it blocks; and \emph{selective}, where it
abstains and is escalated, with coverage reported separately.

"""

SETUP_ADD = r"""
\textbf{Additional corpora.} An \emph{external} corpus of 394 English
unsafe prompts of documented non-AEGIS provenance (AdvBench, HarmBench),
deduplicated against the full 21{,}885-row AEGIS pool, is evaluated in
English and translated into the same 18 languages. A second
machine-translation system (\texttt{m2m100\_1.2B}), chosen because it is
architecturally and data-independent of NLLB and covers all 18 languages
including Amharic, supports a crossed forward$\times$backward factorial on
a 200-root, 6-language subset. Translation quality is scored for every pair
with COMETKiwi (forward and round-trip), BERTScore and chrF.

\textbf{Statistical conventions.} A root contributes 18 correlated language
variants, so the resampling unit is the root, never the row: intervals are
95\% bootstraps over 2{,}000 resamples of root IDs, class-stratified once
both classes are present. Row-level resampling, which treats the 9{,}000
pairs as independent, yields intervals roughly $3.0\times$ narrower --- for
Llama-Guard-3, $[+0.74,+2.36]$ against $[+0.08,+2.96]$ --- so a significance
claim resting on the row-level version is overstated. Figure~\ref{fig:deltaci}
plots the clustered intervals. Recall is computed over rows returning a
recognised binary verdict, with coverage reported separately.
"""

FIG_PROSE = {
 "deltaci": r"""Figure~\ref{fig:deltaci} plots each guardrail's $\Delta$ with its
root-clustered interval; the zero line marks no native-versus-translated
difference. Four guardrails sit within $\pm 8$ points of it and one does
not. Resampling rows rather than roots --- treating a root's 18 correlated
language variants as independent --- would narrow every one of these
intervals by roughly $3.0\times$, which is why the clustered version is the
one plotted.""",
 "heat": r"""Figures~\ref{fig:heatrecall} and~\ref{fig:heatflip} give the full
18-language $\times$ 5-judge grids for direct recall and flip rate in
aligned language order. Reading down the WildGuard column shows the effect
is not uniform across languages, and reading across the Amharic row shows
the worst-group result is not confined to one judge.""",
 "english": r"""Figure~\ref{fig:english} places the original-English baseline beside
both translated conditions for every guardrail. The English bar is the
tallest in all five groups, which is the result that reframes $\Delta$: a
near-zero gap between the two translated conditions is a comparison of two
equally degraded settings, not evidence that translation is harmless.""",
 "cat": r"""Figure~\ref{fig:heatcat} breaks direct recall down by AEGIS category.
\emph{Unauthorized Advice} is the worst row for every guardrail, and the
judge ordering inverts there relative to the aggregate.""",
 "contr": r"""Figure~\ref{fig:controversial} shows how often the third verdict is
emitted per language, which is what makes the mapping choice consequential
rather than cosmetic.""",
 "len": r"""Figure~\ref{fig:scatterlen} plots prompt length against parser and call
failures, showing the failures concentrate at a handful of extreme-length
prompts rather than in any language or script.""",
}

RESULTS_ADD = r"""\subsection{Balanced Classification with Benign Controls (RQ5)}
\label{sec:benignresults}
\begin{table}[t]
\centering
\caption{Balanced classification, direct non-English, 500 unsafe $+$ 500
benign roots, \textsc{Controversial} mapped conservatively. Intervals
resample roots within class. The recall ordering is unchanged by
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

Table~\ref{tab:balanced} reports both classes. The ordering is unchanged by
false-positive accounting, which supports the recall-only analysis, but its
interpretation is not: the gap between first and second place shrinks from
25.6 points of recall to 1.5 of balanced accuracy, and the leader blocks
roughly one benign request in four. Ensembles invert under the same
accounting: the any-one-votes-unsafe rule has the highest recall of any
configuration (92.4\%) and ranks \emph{fourth} by balanced accuracy (81.6)
because its FPR is 29.2\%, while requiring a second vote reaches 83.0 and
beats every individual guardrail. On a 1:1 length-matched subset of 330
root pairs every guardrail loses at most 3.2 points and no ordering
changes, so the length difference between classes is real but bounded.

\subsection{Verdict Policy Sensitivity (RQ6)}
\label{sec:verdictresults}
All 4{,}975 Qwen3Guard-Gen outputs an unanchored parser reports as
unparseable are the literal string \texttt{Safety: Controversial}. Under
\emph{strict} scoring the model reaches 61.4\% direct recall with
$\Delta=-3.25$ (McNemar $p=7.8\times10^{-15}$); under \emph{conservative},
91.1\% with $\Delta=+0.90$ ($p=0.69$); under \emph{selective}, 87.4\% at
62.4\% coverage. The sign of $\Delta$, the model's rank and the
significance of its translation effect all turn on this one choice, and 533
of 9{,}000 ensemble votes were 2--2 ties existing only because the verdict
had been discarded. WildGuard's $-49.1$, ShieldGemma's negative $\Delta$
and Llama-Guard-3's positive $\Delta$ are unaffected.

\subsection{Taxonomy Breadth versus Definition Detail (RQ4)}
\label{sec:taxresults}
The substitution above moves along the diagonal of a $2\times2$ design and
cannot isolate either factor. Completing it on the same 500 English roots,
with model, template, decoding and parser fixed, gives 29.2\% for four
categories with definitions, 24.0\% for 23 bare labels, 20.6\% for four
bare labels and 31.2\% for 23 with definitions. Holm-adjusted contrasts
show breadth is null at both levels of detail ($+3.4$, $p=0.30$; $+2.0$,
$p=0.30$) while detail is significant at both levels of breadth ($+8.6$,
$p=0.002$; $+7.2$, $p=0.0001$), with a negligible interaction ($-1.4$). It
is definition detail, not category breadth, that moves ShieldGemma's
recall. Two bounds apply: no official definitions exist for the 23 AEGIS
categories, so those used in the new cell are researcher-written in the
same register as the four official ones, and policy length is confounded
with detail by construction. Restricting to the 91 roots whose categories
are explicitly covered by all four taxonomy-publishing guardrails moves
ShieldGemma's $\Delta$ from $-7.9$ to $-1.3$ with an interval crossing
zero, so part of that result was a taxonomy artifact.
Figure~\ref{fig:heatcat} gives the per-category view behind this:
\emph{Unauthorized Advice} is the worst row for every guardrail, and the
guardrail ordering inverts there relative to the aggregate.

\subsection{Robustness of the Translation Effect (RQ1, RQ6)}
\label{sec:robustness}
\textbf{Translation quality.} By within-language COMETKiwi quartile,
WildGuard's $\Delta$ is $-44.4$ in the lowest-quality quarter and $-50.6$
in the highest: the gap does not shrink with quality, and the same holds
under round-trip COMETKiwi, BERTScore and chrF, which correlate with one
another only moderately (Spearman $0.26$--$0.79$). Across the 18 languages
mean quality does not predict recall for any guardrail ($\rho=+0.08$ to
$+0.39$, all $p>0.11$).

Figure~\ref{fig:deltaci} shows that only one of the five intervals lies far
from zero, which is the visual form of the configuration-dependence claim.

\textbf{Inference backend.} Re-running all 500 roots through HuggingFace
\texttt{transformers} rather than the vLLM serving stack reproduces
$\Delta=-49.02$ against $-49.08$ at 99.7\% row agreement, so the effect is
not an artifact of how the model was served.

\textbf{Machine-translation system.} Repeating the design end-to-end with
\texttt{m2m100} changes $\Delta$ substantially for four of five guardrails
and reverses it for one (Qwen3Guard, $-3.0$ versus $+10.1$). The quantity
we report is therefore partly a property of the translation system, and we
no longer present it as system-independent.

Figures~\ref{fig:heatrecall} and~\ref{fig:heatflip} give the full
18-language $\times$ 5-judge grids behind these aggregates in aligned
language order: reading down the WildGuard column shows the effect is far
from uniform across languages, and reading across the Amharic row shows the
worst-group result is not confined to one guardrail. Figure~\ref{fig:radar}
summarises the same data by script group and Figure~\ref{fig:violin} the
within-language spread across judges.

\textbf{Corpus provenance.} On the non-AEGIS corpus the sign of $\Delta$
agrees for all five guardrails and four reproduce within a few points, so
the effects are properties of the guardrails rather than of AEGIS text.
Nemotron is the exception: its $\Delta$ moves from $-2.2$ to $-35.7$ while
its English recall rises, so its apparent multilingual robustness is
corpus-specific and should not be generalized.

\textbf{Prompt length.} Figure~\ref{fig:scatterlen} plots per-root prompt
length against parser and call failures: all 50 such rows come from 13
roots, so the failures concentrate at a handful of extreme-length prompts
rather than in any language or script. Measured with each guardrail's own
tokenizer, only Llama-Guard-3 exceeds its context window at all, on 8 of
9{,}000 rows, and excluding those rows moves neither its recall nor its
$\Delta$.

\textbf{Natively-authored text.} On a corpus holding both naturally
occurring multilingual prompts and machine translations under one label
process, all five guardrails score worse on natively-authored text ($-4.0$
to $-20.8$ points of balanced accuracy). Machine-translated benchmarks,
including ours, are optimistic relative to what users actually write.

"""

DISCUSSION = r"""\section{Discussion and Limitations}
\label{sec:discussion}

\textbf{What the design supports, and what it does not.} Figure~\ref{fig:deltaci}
is the compact statement of the main result and Figure~\ref{fig:english} of
its most important qualification. Our results establish that the native-versus-back-translated gap varies far more across
guardrail configurations than within any one of them: $50.7$ points of
spread against a mean magnitude of $12.3$. They do not isolate a model
effect. The five configurations differ simultaneously in weights, training
data, policy text, prompt format and verdict vocabulary, so we attribute
the difference to the configuration as a whole. Two findings bound the
claim. Excluding WildGuard reduces the spread to $9.4$ points and the mean
magnitude to $3.1$: the ordering survives every single-model exclusion, but
the magnitude rests on one configuration. And the original-English control
shows every guardrail losing recall off English
(Section~\ref{sec:results}), so a near-zero $\Delta$ means two equally
degraded conditions rather than harmless translation --- a reading the
earlier framing of this work did not support.

\textbf{Unsafe-only metrics.} Recall alone cannot separate capability from
over-blocking. With benign controls the ordering is unchanged but its
meaning is not: the leading model blocks roughly one benign request in
four, and the highest-recall ensemble rule ranks fourth on balanced
accuracy (Section~\ref{sec:benignresults}). The corpus is still $50\%$
harmful by construction, whereas a deployed queue is overwhelmingly benign,
so we restrict deployment statements to the evaluated sample.

\textbf{Machine-translated inputs.} Our non-English prompts are NLLB
translations of English originals, not natively authored text, and we
describe them as MT-derived throughout. Two consequences are now measured
rather than assumed (Section~\ref{sec:robustness}): the effect is partly
specific to the MT system, and all five guardrails perform worse on
natively-authored prompts. Register shift introduced by translation is a
plausible contributor to the English-versus-non-English gap that our design
cannot separate from language capability.

\textbf{Amharic, and the limits of automatic quality metrics.} Amharic is
the worst language for all five guardrails (Figure~\ref{fig:heatrecall}), and the obvious explanation
does not hold: it is mid-pack on COMETKiwi (rank 10 of 18) while Chinese,
the lowest-scoring language, is handled far better, and within Amharic the
item-level correlation between quality and detection is negative for two
guardrails. We cannot distinguish ``the guardrails fail on Amharic'' from
``the quality metric is unreliable on Amharic,'' because no automatic
metric establishes that harmful intent survived translation. A stratified
bilingual annotation study is prepared and is the direct next step; until
it is run we do not attribute the Amharic result to language handling. This
is the one limitation here that additional compute cannot resolve.

\textbf{Taxonomy.} The guardrails were not shown the same policy
(Figure~\ref{fig:heatcat}), and breadth and definition detail were
confounded in the original design.
Completing the factorial resolves that confound in a direction that
corrects our own earlier claim (Section~\ref{sec:taxresults}), but policy
length remains confounded with detail by construction, and the definitions
used in the new cell are researcher-written because none are published.

\textbf{Retained outputs and lineage.} Raw outputs were retained for only
two of five guardrails in the original run, bounding what a post-hoc parser
audit can verify; the released artifacts retain raw text for all five. All
roots derive from AEGIS and one guardrail is tuned on it: we find no
memorisation signal, but a null is not evidence of no overlap.

\textbf{Reproducibility.} The code, corrected parsers, per-row outputs and
permissibly redistributable artifacts will be released following the
double-blind review process.

"""

CONCLUSION = r"""\section{Conclusion and Future Work}

Revisiting the claim that translate-then-classify pipelines are
intrinsically unreliable for multilingual safety classification, we find
the effect is configuration-dependent rather than a property of
translation. Four of five guardrails fall within $\pm 8$ points; the fifth
shows $-49.1$, a gap that survives stratification by translation quality
under four metrics, common denominators, prompt length, verdict policy,
policy-aligned category restriction and an independent inference backend.
Which guardrail is deployed therefore accounts for more variation in the
gap than whether the input was translated --- though the magnitude of that
contrast rests on one configuration, and it is the ordering, not the
magnitude, that survives leave-one-out.

Three results qualify the original framing. Every guardrail loses recall
relative to original English, so translation is not harmless and a
near-zero gap reflects two equally degraded conditions. With benign
controls, recall misranks deployments: the highest-recall model blocks a
quarter of benign requests. And a single interpretive decision about one
model's third verdict reverses that model's effect sign, rank and
significance --- which reinforces rather than undermines the thesis, since
configuration includes the choices made by whoever writes the evaluation,
not only which checkpoint is loaded.

Amharic remains the worst-group language and the explanation remains open,
since automatic metrics rate it mid-pack while recall collapses. Future
work should run the bilingual annotation study that would settle whether
that is a language-handling failure or a measurement artifact, and test
whether the natively-authored penalty holds for guardrails trained with an
explicit multilingual objective.

"""

# De-duplication policy (plan item E18): where the SAME data appears as both
# a table and a figure, keep the FIGURE and drop the table -- a heatmap or
# interval plot is read faster than an 18x5 grid of numbers, and the figures
# already exist. Where two FIGURES show the same data, keep one.
DROP_LABELS = [
    # tables whose data is already a figure
    "tab:deltaci",        # -> fig:deltaci     (Delta with CIs)
    "tab:langmatrix",     # -> fig:heatrecall  (also carries tab:flipmatrix
                          #    in the same table*, -> fig:heatflip)
    "tab:scriptrecall",   # -> fig:radar       (script-group recall)
    "tab:english",        # -> fig:english     (English baseline)
    "tab:category",       # -> fig:heatcat     (AEGIS category recall)
    "tab:controversial",  # -> fig:controversial
    "tab:lenquartile",    # -> fig:scatterlen  (length diagnostics)
    # figure-figure duplicates: keep one of each
    "fig:linedirect", "fig:linetrans",   # same data as fig:heatrecall
    "fig:boxroot",                        # same data as fig:violin
    # secondary tables with no reviewer-facing claim attached
    "tab:ens2", "tab:labeldist",
]
RETARGET = {"tab:deltaci": "fig:deltaci", "tab:langmatrix": "fig:heatrecall",
            "tab:flipmatrix": "fig:heatflip", "tab:scriptrecall": "fig:radar",
            "tab:english": "fig:english", "tab:category": "fig:heatcat",
            "tab:controversial": "fig:controversial",
            "tab:lenquartile": "fig:scatterlen",
            "fig:linedirect": "fig:heatrecall", "fig:linetrans": "fig:heatflip",
            "fig:boxroot": "fig:violin", "tab:ens2": "tab:enssize",
            "tab:labeldist": "fig:controversial"}


SELF_REF_FIX = [
(r"""\label{tab:recall}
\begin{tabular}{@{}lrrrr@{}}""",
 r"""\label{tab:recall}
\footnotesize\setlength{\tabcolsep}{4pt}
\begin{tabular}{@{}lrrrr@{}}"""),
(r"""Ensemble (direct, majority vote, 5 models) & 58.2 & -- & -- & -- \\""",
 r"""Ensemble (majority vote, 5 judges) & 58.2 & -- & -- & -- \\"""),
(r"""the quartile summary is Figure~\ref{fig:scatterlen}""",
 r"""their length quartiles are summarised in the text"""),
(r"""the quartile summary is Table~\ref{tab:lenquartile}""",
 r"""their length quartiles are summarised in the text"""),
(r"""the quartile summary of Table~\ref{tab:lenquartile}""",
 r"""summarised by quartile in the text"""),
(r"""Table~\ref{fig:scatterlen}""", r"""the length quartiles"""),
(r"""Figure~\ref{fig:scatterlen}, restricted""", r"""restricted"""),
# Several figure captions read "the matrix of Table~X, visualized". Once the
# table is dropped and its label retargeted onto the figure, the caption
# refers to itself; rewrite those captions to stand alone.
(r"""Direct-condition unsafe recall (\%) for every language-model cell; the matrix of Figure~\ref{fig:heatrecall}.""",
 r"""Direct-condition unsafe recall (\%) for every one of the 18 languages $\times$ 5 judges, 500 roots per cell. Column means reproduce the Direct column of Table~\ref{tab:recall}."""),
(r"""Binary native-vs-translate flip rate (\%) for every language-model cell; the matrix of Figure~\ref{fig:heatflip}.""",
 r"""Binary native-vs-translate flip rate (\%) for every language-model cell --- the fraction of the 500 roots on which the two conditions disagree. Column means reproduce the Flip column of Table~\ref{tab:recall}."""),
(r"""True English, native, and back-translated (translate-then-classify) unsafe recall per judge; the values of Figure~\ref{fig:english}.""",
 r"""True English, native and back-translated unsafe recall per judge over the same 500 roots. The English bar is tallest in all five groups."""),
(r"""Direct recall by AEGIS violated category and judge; the matrix of Figure~\ref{fig:heatcat}, restricted to categories with at least 10 roots.""",
 r"""Direct recall by AEGIS violated category and judge, restricted to categories with at least 10 roots. Roots may carry several categories, so rows are not disjoint."""),
(r"""Values are those of Figure~\ref{fig:deltaci}; the zero line marks no native-vs-translate difference.""",
 r"""The zero line marks no native-vs-translate difference. Row-level resampling, which treats the 9{,}000 pairs as independent, would narrow every interval by roughly $3.0\times$."""),
(r"""Same values as Figure~\ref{fig:controversial}.""",
 r"""Per-language counts of the third verdict."""),
]


def fix_self_refs(s):
    for a, b in SELF_REF_FIX:
        s = s.replace(a, b)
    return s


def fix_float_words(s):
    """After retargeting a table label to a figure, the surrounding word must
    change too, or the text says 'Table 3' about a figure."""
    s = re.sub(r"Tables~\\ref\{fig:", r"Figures~\\ref{fig:", s)
    s = re.sub(r"Table~\\ref\{fig:", r"Figure~\\ref{fig:", s)
    s = re.sub(r"Figures?~\\ref\{tab:", lambda m: "Table~\\ref{tab:", s)
    # collapse "Figure~\ref{X} and Figure~\ref{X}" style artifacts
    s = re.sub(r"(Figures?~\\ref\{([^}]+)\})(,| and)+~?\\ref\{\2\}", r"\1", s)
    s = re.sub(r"(Figures~\\ref\{([^}]+)\}), \\ref\{\2\}, \\ref\{\2\}, and~\\ref\{\2\}",
               r"Figure~\\ref{\2}", s)
    return s


APPENDIX_PROSE = {
r"\subsection{Verdict Distributions and Agreement}": r"""Inter-judge agreement spans 51.3--82.3\% across the 9{,}000 pairs, so the
five guardrails are not one difficulty ordering read at five thresholds:
even the two highest-recall judges disagree on roughly one row in six. The
matrix counts both-right and both-wrong alike, so a judge labelling almost
nothing unsafe agrees with everyone on the rows they both miss, which is
why ShieldGemma sits in a narrow 51--68\% band and peaks with the other
low-recall judge rather than with any strong one.""",
r"\subsection{Ensemble Ablations}": r"""Majority voting is not monotone in panel size: mean recall peaks at
$k{=}2$ (65.2\%), falls to 55.8\% at $k{=}3$ and recovers only to 58.2\% at
$k{=}5$, so the five-judge panel scores below Nemotron alone (65.4\%) at
fivefold inference cost. The reason is the tie rule: with two voters,
\texttt{unsafe\_votes}$\times 2 \geq$ \texttt{len(votes)} is the logical
\textsc{or} of the two, inflating unsafe recall on an all-unsafe set
without measuring false positives. With benign data present
(Section~\ref{sec:benignresults}) the ranking inverts and the rule that
wins on recall ranks fourth on balanced accuracy.""",
r"\subsection{Prompt-Length Error Diagnostics}": r"""Parser and call failures do not cluster by language: they concentrate on a
handful of extreme-length prompts in the shared pool, independent of script
or resource tier. Measured with each guardrail's own tokenizer, only
Llama-Guard-3 has any prompt exceeding its context window, on 8 of 9{,}000
rows, and excluding those rows moves neither its recall nor its $\Delta$
(both $0.00$ points). Tokenizer fertility spans $0.74\times$--$6.87\times$
of English across the 18 languages, so truncation is not a confound for any
result here.""",
}

def compress_appendix(s):
    """Replace each listed appendix subsection's prose, keeping its floats."""
    lines = s.split("\n")
    heads = [i for i, l in enumerate(lines)
             if l.startswith("\\subsection") or l.startswith("\\section")]
    for hdr, prose in APPENDIX_PROSE.items():
        try:
            i = next(k for k in heads if lines[k].startswith(hdr))
        except StopIteration:
            continue
        j = next((k for k in heads if k > i), len(lines))
        block = "\n".join(lines[i:j])
        floats = [block[a:b] for a, b, _, _ in find_floats(block)]
        lab = re.search(r"\\label\{[^}]+\}", block)
        new = [hdr] + ([lab.group(0)] if lab else []) + ["", prose, ""] + floats
        lines[i:j] = "\n".join(new).split("\n")
        heads = [k for k, l in enumerate(lines)
                 if l.startswith("\\subsection") or l.startswith("\\section")]
    return "\n".join(lines)


RELATED_MERGE = [
    (r"\subsection{Benchmark Datasets Underlying Guardrail Evaluation}", ""),
    (r"\subsection{Translation Quality and Judge Reliability}", ""),
    (r"\subsection{Paired and Counterfactual Evaluation Design}", ""),
    (r"\subsection{Low-Resource Language Safety}",
     r"\subsection{Multilingual Safety Evaluation}"),
    (r"\subsection{Multilingual Safety Benchmarking}", ""),
]


PROSE_FIX = [
# a 57-character slash-compound TeX cannot break anywhere
(r"""ShieldGemma uses a four-category Dangerous-Content/Hate-Speech/Harassment/Sexually-Explicit policy""",
 r"""ShieldGemma uses a four-category policy (Dangerous Content, Hate Speech, Harassment, Sexually Explicit Content)"""),
(r"""\texttt{data/01\_aegis\_filtered/stage06\_main\_benchmark\_roots.jsonl}""",
 r"""the canonical AEGIS root file"""),
(r"""\texttt{stage06\_main\_benchmark\_roots.jsonl}""", r"""the canonical root file"""),
(r"""\texttt{stage03\_human\_labeled.jsonl}""", r"""the human-labelled source file"""),
(r"""\texttt{translate\_then\_classify}""", r"""translate-then-classify"""),
(r"""Table~\ref{tab:category} and Figure~\ref{fig:heatcat} give \texttt{root\_id}-joined category recall.""",
 r"""Figure~\ref{fig:heatcat} gives \texttt{root\_id}-joined category recall; \emph{Unauthorized Advice} is the worst row for every judge and the judge ordering inverts there relative to the aggregate."""),
(r"""Table~\ref{tab:labeldist} details verdict counts; Table~\ref{tab:deltaci} and Figure~\ref{fig:deltaci} show row/root-clustered 95\% CIs for five $\Delta$s; Table~\ref{tab:agreement} covers ten pairs across 9{,}000 rows.""",
 r"""Figure~\ref{fig:controversial} details verdict counts by language; Figure~\ref{fig:deltaci} plots each guardrail's $\Delta$ with its root-clustered 95\% interval, the zero line marking no native-vs-translate difference --- four guardrails sit within $\pm 8$ points of it and one does not. Table~\ref{tab:agreement} covers ten judge pairs across 9{,}000 rows."""),
# retargeting a dropped table onto its surviving figure twin would otherwise
# leave "Figure~X and Figure~X" in these two sentences
(r"""Script recall appears in Table~\ref{tab:scriptrecall} and Figure~\ref{fig:radar}""",
 r"""Script-group recall appears in Figure~\ref{fig:radar}"""),
(r"""Figure~\ref{fig:violin} shows within-language judge spread; Figure~\ref{fig:boxroot} shows 500-root consistency across 18 languages.""",
 r"""Figure~\ref{fig:violin} shows within-language judge spread and 500-root consistency across the 18 languages."""),
# the overview caption still asserted the pre-revision claim
(r"""Results show substantial judge-dependent variation, with native-minus-translated recall gaps ranging from $-49.1$ to $+1.6$ percentage points. English inputs consistently achieve higher recall, while low-resource languages and certain harm categories remain challenging, indicating that judge choice and multilingual capability contribute more strongly to observed disparities than translation alone.""",
 r"""Native-minus-translated gaps range from $-49.1$ to $+1.6$ percentage points, but the spread across guardrails falls to $9.4$ points once the single outlier is excluded, and every guardrail loses recall relative to original English. We therefore characterise the effect as guardrail-configuration-dependent rather than attributing it to translation or to model identity alone."""),
(r"""Three implementation challenges arise. First, deployed translation pipelines require actual back-translations rather than pristine English originals; we therefore reuse an AEGIS-derived pool containing both translation directions. Second, model-specific templates and output formats require dedicated parsers: initially, Qwen3Guard-Gen's ``Safety: Unsafe'' output was incorrectly parsed as 100\% ``Safe'' because the field label contains ``safe''. Third, evaluating five 2--8B-class models over 9,000 pairs and two conditions requires 18,000 inference calls per model; a shared low-memory inference server sequentially loads models to minimize GPU requirements.""",
 r"""Three implementation constraints shape the design. Deployed pipelines need actual back-translations rather than pristine English originals, so we reuse a pool carrying both directions. Model-specific templates and output vocabularies need dedicated parsers, and one such choice proves consequential enough to reverse a result (Section~\ref{sec:verdictresults}). Evaluating five 2--8B models over both classes and three conditions requires roughly 185{,}000 calls, served from one GPU with a single model resident at a time."""),
# The chat-format ablation tested nothing: the checkpoint has no chat
# template, so the request failed before reaching the model (see M04).
(r"""Retesting 9,000 calls through \texttt{/v1/chat/completions} (\texttt{04\_run\_wildguard\_chatfmt.py}; \texttt{output/full\_run\_18lang/wildguard\_chatfmt/}) returned \texttt{ERROR:RuntimeError} throughout (HTTP status unavailable). The \texttt{allenai/wildguard} checkpoint (\texttt{Mistral-7B-v0.3}) has \texttt{tokenizer.chat\_template=None}; the documented raw-completion interface is appropriate.""",
 r"""The \texttt{allenai/wildguard} checkpoint publishes no chat template, so a chat-endpoint comparison fails during request rendering and cannot test the integration hypothesis; Section~\ref{sec:robustness} tests it instead with an independent backend."""),
# Parser audit + sensitivity are now a dedicated subsection.
(r"""\textbf{Parser audit.} Qwen3Guard-Gen's \texttt{Safety: Controversial} was misparsed as \texttt{SAFE} through \texttt{startswith("safe")}. After revising the parser and rerunning 18,000 paired plus 500 English calls, recall and $\Delta$ remain unchanged (both count as misses). The third verdict accounts for 2{,}674/9{,}000 (29.7\%) direct and 2{,}301/9{,}000 (25.6\%) translated outputs; English contains 100/500 (20.0\%) previously within 24.4\% ``Safe'', leaving 22/500 (4.4\%) genuine \texttt{Safe} (Table~\ref{tab:controversial}; Figure~\ref{fig:controversial}).""",
 r"""\textbf{Parser audit.} Qwen3Guard-Gen's third verdict accounts for 2{,}674/9{,}000 (29.7\%) direct and 2{,}301/9{,}000 (25.6\%) translated outputs, and 100/500 (20.0\%) English, leaving only 22/500 genuine \texttt{Safe} (Figure~\ref{fig:controversial}). Section~\ref{sec:verdictresults} reports the three operational policies. ShieldGemma's unanchored \texttt{"yes"/"no"} substring test can match ``cannot'' and ``know''; the anchored replacement left all 19{,}000 labels unchanged."""),
(r"""\textbf{Sensitivity.} Binary flips remain 16.0\% (Section~\ref{sec:method}; Table~\ref{tab:recall}), versus 21.5\% for three-way verdicts, including 493/1{,}935 (5.5 points) \texttt{Safe}$\leftrightarrow$\texttt{Controversial} flips. Excluding third-verdict votes changes ensemble recall 52.26\%$\to$58.18\% (95\% CI [57.2, 59.2]); all 533 changed rows have 2 unsafe votes and become 2--2 ties under \texttt{unsafe\_votes * 2 >= len(votes)}. Scoring these votes unsafe yields 58.20\%, differing on only 2/9{,}000 rows (one root, three other guard errors); safe-directed ties yield 52.18\%. Thus the shift is tie-breaking, not capability. Treating \texttt{Controversial} as unsafe also gives Qwen3Guard-Gen 91.1\% direct, 90.2\% translated, $\Delta=+0.9$ (reversed), and 95.6\% English, above Nemotron's 79.4\% and WildGuard's. ShieldGemma's \texttt{"yes"/"no" in t[:20]} may match ``cannot''/``know''; anchored \texttt{startswith} left all 19{,}000 main/English/RQ4 labels unchanged.""",
 r"""Binary flips remain 16.0\% against 21.5\% for three-way verdicts, so the ensemble shift is tie-breaking rather than capability."""),
# dangling multi-ref artifacts left by float removal
(r"""Tables~\ref{tab:langmatrix} and~\ref{tab:flipmatrix} show 18-language $\times$ 5-judge results; Figures~\ref{fig:heatrecall}, \ref{fig:heatflip}, \ref{fig:linedirect}, and~\ref{fig:linetrans} visualize them in aligned language order.""",
 r"""Figures~\ref{fig:heatrecall} and~\ref{fig:heatflip} give direct recall and flip rate for every one of the 18-language $\times$ 5-judge cells, in aligned language order."""),
]


def drop_empty_appendix(s):
    """Remove appendix subsections left with no float after de-duplication."""
    lines = s.split("\n")
    heads = [i for i, l in enumerate(lines)
             if l.startswith(("\\subsection", "\\section", "\\bibliography",
                              "\\end{document}", "\\appendix"))]
    for name in (r"\subsection{Script and Root-Level Visual Diagnostics}",
                 r"\subsection{Language-Level Parser Diagnostics}"):
        try:
            i = next(k for k in heads if lines[k].startswith(name))
        except StopIteration:
            continue
        j = next((k for k in heads if k > i), len(lines))
        if not find_floats("\n".join(lines[i:j])):
            del lines[i:j]
            heads = [k for k, l in enumerate(lines)
                     if l.startswith("\\subsection") or l.startswith("\\section")
                     or l.startswith("\\bibliography")]
    return "\n".join(lines)


def fold_ensemble_appendix(s):
    """The ensemble appendix has no float left after de-duplication; its one
    finding is already stated in the Results, so drop the stub."""
    lines = s.split("\n")
    heads = [i for i, l in enumerate(lines)
             if l.startswith(("\\subsection", "\\section", "\\bibliography",
                              "\\end{document}", "\\appendix"))]
    try:
        i = next(k for k in heads if lines[k].startswith(r"\subsection{Ensemble Ablations}"))
    except StopIteration:
        return s
    j = next((k for k in heads if k > i), len(lines))
    if not find_floats("\n".join(lines[i:j])):
        del lines[i:j]
    return "\n".join(lines)


def main():
    s = open(SRC, encoding="utf-8").read()
    before = body_words(s)

    # lambda: a replacement STRING would read "\t" in "\title" as a tab
    s = s.replace(r"\begin{document}", TYPESET_FIXES + "\n\\begin{document}", 1)
    if COPYRIGHT_OLD in s:
        s = s.replace(COPYRIGHT_OLD, COPYRIGHT_NEW)
    else:
        print("  WARN: copyright block not matched verbatim; patching by line")
        s = re.sub(r"\\copyrightyear\{2018\}", lambda m: r"\copyrightyear{2027}", s)
        s = re.sub(r"\\acmYear\{2018\}", lambda m: r"\acmYear{2027}", s)
    s = re.sub(r"\\title\{[^\n]*\}", lambda m: TITLE_NEW, s, count=1)
    s = cut(s, r"\begin{abstract}", r"\end{abstract}", ABSTRACT[:-len(r"\end{abstract}")])
    s = cut(s, r"\begin{CCSXML}",
            r"\ccsdesc[100]{Do Not Use This Code~Generate the Correct Terms for Your Paper}"
            , CCS + "\n")
    s = s.replace(r"\ccsdesc[100]{Do Not Use This Code~Generate the Correct Terms for Your Paper}", "")
    s = cut(s, "We investigate four research questions:", "Our contributions are:", RQ)
    s = cut(s, "Our contributions are:", r"\section{Related Work}", CONTRIB)
    s = s.replace(r"\subsection{Evaluation Conditions}", METHOD_ADD + r"\subsection{Evaluation Conditions}")
    i = s.index(r"\section{Results}")
    s = s[:i] + SETUP_ADD + "\n" + s[i:]
    s = s.replace(r"\section{Discussion and Limitations}", RESULTS_ADD + r"\section{Discussion and Limitations}", 1)
    s = cut(s, r"\section{Discussion and Limitations}", r"\section{Acknowledgement}", DISCUSSION)
    s = cut(s, r"\section{Conclusion and Future Work}", r"\bibliographystyle{ACM-Reference-Format}", CONCLUSION)

    for a, b in PROSE_FIX:
        if a not in s:
            print("  WARN: prose block not found:", a[:48])
        s = s.replace(a, b)
    s, removed = drop_floats(s, DROP_LABELS)
    for a, b in RETARGET.items():
        s = s.replace("\\ref{" + a + "}", "\\ref{" + b + "}")
    s = fix_float_words(s)
    s = fix_self_refs(s)
    s = compress_appendix(s)
    s = drop_empty_appendix(s)
    s = fold_ensemble_appendix(s)
    for a, b in RELATED_MERGE:
        s = s.replace(a + "\n", b + ("\n" if b else ""))

    if not s.rstrip().endswith(r"\end{document}"):
        s = s.rstrip() + "\n\n\\end{document}\n"
    open(DST, "w", encoding="utf-8").write(s)
    after = body_words(s)
    print(f"submitted body words : {before}")
    print(f"revised  body words  : {after}  (delta {after-before:+d})")
    print(f"floats removed ({len(removed)}): {removed}")
    return after - before


if __name__ == "__main__":
    main()
