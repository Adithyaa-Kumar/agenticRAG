# RESEARCH STATE (2026-12-24) - single source of truth. FROZEN until a pre-registered gate fails.
No paper writing until a novelty claim is supported by a passed gate.

## 1. The problem statement (one sentence, frozen)
When a retrieval-augmented agent answers wrongly because evidence it relies on is corrupted AND that evidence is redundant (the same false claim appears in several documents), is the culprit a single item or a SET of items, and how many replay probes does a diagnoser need to recover a minimal repair set?
This is the question we started with ("attribution ambiguity", set-valued repair); what changed over four days was the substrate and the contribution we claimed, not the question. I (the assistant) let the claimed contribution be reframed after every failure. That stops here.

Research questions (each has an owner stage and a falsifiable outcome):
- RQ1 structure: in agentic RAG with redundant corruption, how often is the minimal repair family non-trivial, i.e. not simply 'restore the corrupted copies the agent read'? (Stage D, gate D3 >= 0.30)
- RQ2 baselines: how do published diagnoser families score against the exhaustive family, relative to structural floors? (Stage C done at k=1; Stage D/E for sets)
- RQ3 budget: accuracy vs number of replay probes; does a prior-guided policy beat earliest-first and exhaustive at equal probes? (Stage E, offline on Stage D tables)
Outcomes: RQ1 positive -> RQ2/RQ3 give the paper. RQ1 negative -> the answer is 'in agentic RAG the repair set is what the agent read'; we report it, stop claiming a method, and fall back to the measurement contributions in section 3.

## 2. Failure history (what we tried, what happened, what it taught)
| # | Attempt | Evidence | Lesson |
|---|---|---|---|
| 1 | Parallel multi-agent RAG on MultiHop-RAG (pipeline v3->v4, scorer v3), tiers D0-D2 (copies of a false claim) | foundation PASS: accuracy 0.9033 (n=300), scorer 0 FP / 0 FN; pilot GO | the substrate worked mechanically; local 3B failed, 7B used |
| 2 | Phase 1 baselines (exact family match D0/D1/D2/D3): LOO 1.00/0.87/0.56/0.46; Shapley 1.00/0.51/0.16/0.00; judge 0.38/0.09/0.02/0.00 | stress tier D3 added (5 copies, 64 states) | THE POSITIVE SIGNAL: single-culprit methods collapse as redundancy grows. Warm-server labels (see 9) |
| 3 | Phase 2 dependence-aware cluster search | H5b vs levelwise FAIL (+4.05 calls [1.41,6.41]); H6 vs random clusters FAIL (+0.11 [-0.25,0.48]); levelwise exact 1.00 at D3 with 16.1 calls | 'dependence-aware' dropped; plain levelwise search is already exact on 64 states |
| 4 | Noise audit, mechanism, aggregation rules | family identical in 14/24 reruns; break rate 1.4% (D2) / 2.7% (D3) per added unit, flat across types; best rule state accuracy 0.756/0.802 vs majority 0.721/0.792 | non-monotone repair is noise-like, not a structured mechanism; no mechanism claim |
| 5 | Novelty check | MRFR 2608.29228 already publishes set-valued minimal repair families with call-saving search (GCJR 25.3 vs 56.3 calls; q <= 2; no RAG) | contributions 1 and 3 not novel; reset |
| 6 | C1 v1: MuSiQue agentic RAG, paragraph faults | usable 40/150; single-fault failed/absorbed hop1 6/34, hop2 8/32, hop3 35/5; last-hop rule 0.74 vs LOO 0.79 on k>=2 | early faults are healed; hop 3 decides; the benchmark is solvable by structure |
| 7 | C1 v2: notes agent | usable 18/80; structure 0.464 (v1 ~0.07) but hop-1 fault applied in 8/18 | an LLM in the fault-injection path made application uncertain; gate NOT-OK |
| 8 | Instrument audit (Stages A, A2) | warm server identical in all passes 0.825; fresh mode 0.995 (6.2 s/call) | every label before 2026-12-23 is a history-dependent single sample (pilot evidence only) |
| 9 | Stage C reproduction (fresh mode, 41 usable) | recovery 0.80/0.78/0.12; coverage 0.88/0.00/0.03; judge_bin 0.00/0.11/0.83; frozen-hop 0.12/0.22/0.97; regen 1.00 | published pattern reproduced; judges track a hop-3 prior; early hops show downstream dependence |
Pattern across failures: (a) we validated hypotheses before validating the instrument; (b) we checked novelty after building; (c) we let faults depend on LLM text; (d) we compared methods without structural floors.

## 3. What we hold today (usable results)
- Certified replay mode (fresh, 0.995) and a replay-certificate protocol.
- Structural-floor audits (last-hop 0.74 / 0.46 vs LOO 0.79 / 0.55 on multi-fault C1 v1 / v2).
- A reproduction of AgenticRAG-FP's qualitative pattern on a local 7B agent.
- Positional-prior and prompt-style sensitivity of LLM judges (n small at hops 1-2).
- Phase 1 evidence (warm mode) that single-culprit methods collapse under redundancy in a synthetic parallel pipeline.
None of these is a method novelty. They are the measurement base on which RQ1-RQ3 stand.

## 4. Baselines: what exists, what is missing
| Baseline | Status |
|---|---|
| earliest-hop coverage; judge AAO / SbS / Bin; frozen-hop; regeneration (k=1) | DONE, fresh mode (Stage C) |
| leave-one-out, Shapley, levelwise, loo_pairs, ddmin_enum (set search on exhaustive tables) | code exists (Phase 1/2); re-run OFFLINE on Stage D tables (no model calls) |
| structural floors (all/first/last/read-set/singletons) | in Stage D code |
| MRFR / GCJR-style graph-guided set search (the strongest published set-valued baseline) | MISSING: only a summary read; needs full-text reading and a reimplementation before Stage E |
| ContextCite linear surrogate / AttriBoT | MISSING (optional for the paper; literature says LOO/linear fail under redundancy, 2610.26401) |
So: we do NOT yet have the published set-valued baseline. That is the first honest gap before any method claim.

## 5. How failures and papers combine into design constraints
| Source | Constraint on what we do |
|---|---|
| MRFR scoop; our Phase 2 negative | never claim set-valued search or dependence-aware search as new; compare against GCJR |
| AgenticRAG-FP recovery 0.71/0.70/0.27 + ours 0.80/0.78/0.12 | early-hop faults are healed; put the redundant fault on the decisive hop |
| One Fact, Many Places 2610.26401 (redundancy breaks single-region attribution) | supports RQ1 in documents; ours is the agentic-trajectory version |
| 2606.15621 + our Stage A/A2 | certified (fresh) mode only; print the 0.5% residual |
| 2610.17747 + our structural audits | every table prints its structural floor |
| AgenticRAG-FP future work (probe order, budget-4 depth-3, persistent corpus corruption, no-op control) | RQ3 and the Stage D fault model are these declared follow-ups |
| Who&When / CHIEF / BLADE baselines | judge families reproduced; they are single-culprit, so RQ2 asks how they do on SETS |

## 6. Plan (no new directions)
Stage D (running): RQ1. Then Stage E: RQ2 offline on the Stage D tables, MRFR full-text read + GCJR reimplementation, RQ3 frontier. Decision rule after D: pass -> E. Fail -> report 'repair set = read copies', stop method claims, decide between a measurement paper (section 3) and stopping. A second novelty search round (max two) is done before Stage E starts.
Change control: this document changes only through a DECISION_LOG entry that cites a failed pre-registered gate.

## 7. Stage D result (2026-12-24, fresh mode, qwen2.5:7b, 40 valid questions, 14107 s)
Gates D1-D4 all PASS -> STAGE-D-PASS. Failed bundles by number of corrupted copies k=1/2/3 of 3: 5/16/37 of 40 (absorbed 35/24/3). Failed k>=2 bundles: 53 (questions are not independent; cluster CIs in Stage E). Non-trivial share 0.849. Floors (exact family): all_copies 0.06, first 0.13, last 0.09, all_singletons 0.38, read_set 0.15. Regimes among failed k=3: multiple 27, unique_singleton 9, unique_joint 1.
Meaning: RQ1 is answered positively in this substrate (the repair family is rarely the read set). It is a problem-exists result, not a method result.
Statement v2 (docs/NOVELTY_AUDIT.md) is treated as adopted unless the user objects. RQ3 is limited by 2^3 = 8 states; see docs/STAGE_E_SPEC.md E1a.
