# CODE AND LOGIC AUDIT (2026-12-25, uploaded repo agenticRAG-main)
Scope: whole Stage A-F chain (musique -> agent_rag -> c1 -> redundancy -> diagnosers -> stage_e) and all result tables. Older MultiHop-RAG phases: pipeline.py and the reports were read, not re-derived.
MuSiQue text was checked on the 1,000-question public HippoRAG subset; scripts/leakage_audit.py recomputes section A on the full dev file.

## A. Errors that change conclusions
A1 LEAKY FAULTS (c1.build_faults, reused by stage_c, stage_d). Only one paragraph is edited. The clean hop answer is still named in another paragraph for 0.96 of hop-1, 0.89 of hop-2 and 0.07 of hop-3 faults (n=315). Hops 1-2 therefore look "robust" and hop 3 "fragile" partly by construction.
A2 ABSORPTION IS MOSTLY NOT RECOVERY. C1 runs matched to the subset (14 questions, warm mode): of 25 absorbed hop-1/2 faults, 9 had the edited paragraph never read, 14 had the clean answer named in another paragraph the agent read, 2 neither. Being named elsewhere shows the clean chain stays available, not that the agent used it.
A3 WRONG-TYPE SWAPS (agent_rag._shape). "February 7, 2018" has the shape 'cap', so it was replaced by "Arnold Schwarzenegger". Stage D hop 3, k=3 failures: same-kind swaps were adopted in 19/22, different-kind in 2/15. The different-kind cases mostly test a missing answer, not misinformation. E-tau's "any clean copy rescues" mixes both.
A4 NON-INDEPENDENT QUESTIONS. MuSiQue reuses facts: Stage D hop 3 has 40 questions but 28 distinct final facts; hop 1 has 30 and 25; Stage C 41 and 27. The question was treated as the cluster. Clustered by final fact, the k=3 failure rate is 37/40 [0.82, 1.00] at hop 3 and 9/30 [0.14, 0.46] at hop 1.

## B. Errors that weaken claims
B1 probe_regen = 1.00 (Stage C) is true by construction: one fault, so restoring it IS the clean run. It must not be reported as a reproduced result. Stage C reproduces method FAMILIES, not the paper's benchmark.
B2 The agent used all 4 searches in 123/123 Stage C runs. It never stops early, so it behaves like a fixed 8-paragraph reader. State this in the paper.
B3 Clean accuracy is low (about 0.3 of questions pass), so results hold for the questions this 7B agent can solve.
B4 Restoring a copy also changes retrieval: 28/40 hop-3 questions have different read sets across restore states.
B5 Stage C and D did not save the search steps or (Stage C) the read list. Fixed for Stage C and G.
B6 The printed Stage D decision applies Stage D gates to Stage F runs.

## C. Checked and correct
repair_sets.analyze, minimal sets, levelwise search, cache keys and digest guard, fresh-mode separation, scoring direction, paragraph indices. The code computes what it says; the fault design was the problem.

## Status of earlier findings
- Hop-position contrast (Stage C, Stage F): NOT a robustness result until Stage G separates leakage. Hold.
- Dose-response at hop 3 (Stage D): stands as a description, with A3 and A4 disclosed.
- E1 (cheap probes near-optimal): stands.
