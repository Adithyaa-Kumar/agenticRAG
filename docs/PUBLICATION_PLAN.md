# PUBLICATION PLAN (2026-12-24). Goal: one credible, citable, honest AI/ML paper from the work we hold, with a benchmark, reproducible results and one defensible new angle. No manuscript text yet.

## 0. What decides publication (and what does not)
Peer review judges novelty, soundness and significance. A similarity report (our directive: below 12%, plagiarism 0) is a screening hygiene check on written text, not an acceptance criterion; we keep it, and run it on the first full draft. Identifiers are separate from review: a Zenodo DOI is free and immediate (no review); an arXiv ID needs an endorsement for a first submission in a category and is moderated; ORCID is free. Credibility comes from review at a workshop or conference plus released data and code, not from the identifier.

## 1. Working claim (replaces statement v2 only after the user confirms)
Question: which evidence-aggregation rule does an agentic RAG system apply to redundant corrupted and clean copies of a fact, how does that rule change with the number of copies and the hop depth, and which failure-attribution methods does it make easy or hard?
Why this is the right frame for our data: in Stage D, restoring any single read copy repaired most failures (alternative-sufficient, tau = 1). In actual-causality terms the failure is not overdetermined by the corrupted copies, so leave-one-out works. Attribution gets hard exactly when the agent needs a clean majority (tau >= 2) or when repairs re-route retrieval. The study measures where, if anywhere, that happens.
Every outcome is reportable: tau stays 1 (agents are robust to redundant corruption and cheap probes suffice), or tau grows with k / differs by hop (a regime map of when attribution breaks).

## 2. Contributions and kill rules
| # | Contribution | Kill rule |
|---|---|---|
| C1 | Released benchmark: persistent redundant corruption in agentic RAG, exhaustive restore tables (2^k states per question), certified replay (fresh mode), hops 1-3, k = 2..5, with structural and probe floors printed in every table | none; the artifact exists whatever the numbers say |
| C2 | Aggregation-rule map: tau distribution, class shares (any_clean / some_singletons / joint), symmetric-threshold fit, per k and per hop | none (descriptive); pre-registered hypotheses H1-H4 below |
| C3 | Diagnoser consequences: LOO, levelwise, GCJR-style (reimplemented from the paper, read-log slice as graph), Shapley, coverage, frozen/regeneration probes, judge families, scored by exact family match with question-clustered CIs | a method claim only if a policy beats levelwise at equal probes with a CI excluding 0 on two settings; E1 showed no headroom at k=3 hop 3, so expect a measurement result |
| C4 | Protocol: replay certificate + pre-registered gates + structural floors as a reusable reporting checklist (adjacent literature exists; this is an appendix, not a headline) | none |

Hypotheses (fixed now): H1 tau > 1 share grows with k. H2 repair-alone probability depends on copy identity (original paragraph vs mirror) or read order. H3 at hops 1-2 the true family sometimes contains copies that were unread in the all-corrupt run and the read-log slice covers < 0.80 of true families (the E1c prediction moved to non-terminal hops, where Stage C showed path dependence: frozen-hop 0.12/0.22 vs regeneration 1.00). H4 LOO exactness falls with the share of tau >= 2 bundles.

## 3. Steps, cost, order (estimates; Stage D took 14107 s for 40 valid questions, about 350 s per valid question)
| Step | What | Model time | Output |
|---|---|---|---|
| P0 | scripts/stage_e_tau.py on the existing Stage D table | none (seconds) | first look at tau, classes, copy identity; decides how much weight C2 gets |
| P1 | timing pilot: 10 questions at k=4 and a hop-2 copy generalisation | about 1 h | real cost per question; confirms the code change |
| P2a | k=4 on the same 40 questions (8 extra states each, cache reused) | about 2-3 h | dose-response beyond k=3 |
| P2b | hop 2, k=3, 40 valid questions | about 4 h | H3 |
| P2c | hop 1, k=3, 40 valid questions | about 4 h | H3 |
| P2d | hop 3 extended to 80-100 valid questions | about 5-10 h | tighter CIs |
| P2e | k=5 on a 40-question subset | about 4-6 h (uncertain) | upper end of the dose-response |
| P3 | second model (pull a 7-8B Q4 model that fits 6 GB), Stage D at hop 3, k=3 | about 4-5 h plus download | credibility: not one model |
Total with everything about 25-35 h; every step resumes from the cache. P0 is done (E-tau: tau = 1 in 35/37 failed k=3 bundles, joint share 0.12 -> 0.05 from k=2 to k=3, so H1 is unlikely and hops 1-2 carry the open question). Order now: P1 pilots at hops 2 and 1 (docs/STAGE_F_SPEC.md), then P2a, P2b/P2c full runs if the yield rule allows, P3, P2d, P2e. Code needed before P1: generalise enumerate_redundant from hop 3 to hop h and from 2 to up to 4 mirrors (new validated mirrors); spec first, code after.

## 4. Baselines to report
Done in certified mode: earliest-hop coverage, judge AAO / SbS / Bin, frozen-hop, regeneration, LOO, levelwise, GCJR-style (slice and all), ddmin, Shapley b10, structural floors. Missing: AgenticRAG-FP's no-op control; probe-order variants; ContextCite-style linear surrogate (optional, one-shot method); a second model.

## 5. Credibility checklist
Pre-registration by committing each spec before its run (hashes are the timestamp; optionally also a public registry); every table prints n, bundles, clusters, floors and the 0.5% replay residual; LLM-made mirrors and swaps disclosed; negative results reported as results; question-clustered bootstrap CIs; code, tables and certificate released on Zenodo with a DOI plus GitHub; model sha256 recorded; no code copied from unlicensed repositories (AgenticRAG-FP licence unverified: reimplement from the paper); MuSiQue licence verified from the release before redistribution of any text; all writing original, paraphrased with citations.

## 6. Venue options (verify dates when the calls open)
Negative-results / insights workshops (the Insights series held its 2026 edition in October; no 2027 call seen yet); agent-focused workshops (AgenticRAG-FP appeared at REALM 2026; 2027 call not seen); preprint on Zenodo immediately, arXiv after endorsement. Realistic level: workshop. A main-track submission would need C3 to produce a method that wins, which the evidence so far does not support.

## 7. What would make this not publishable
tau = 1 everywhere across hops, k and models AND no second structure appears: then the paper is the dose-response plus the near-optimality of cheap probes, a short negative-results paper at best; we say so and stop expanding.
