# MASTER_CONTEXT (single source of project state; update after each milestone)

**Title:** Diagnosing Attribution Ambiguity in Parallel Multi-Agent RAG: Dependence-Aware Counterfactual Repair Sets
**Question:** Does dependence-aware cluster-level counterfactual intervention beat item-level leave-one-out (LOO) for fault attribution and repair when evidence is redundant or dependent?
**Hypothesis (unproven):** single-fault attribution is ill-posed under redundancy; the right target is the set of inclusion-minimal repair sets, found by cluster-level ddmin-style search. Fault classes: RETRIEVAL / SPECIALIST / ARBITER / NONE.
**Data:** MultiHop-RAG (2556 queries, 609 docs, ODC-BY), raw files immutable. Primary: 816 inference queries (entity answers).
**Stack:** Ollama, qwen2.5:7b study model (qwen2.5:3b dev only), greedy, cached (`CachedLLM`). RTX 3050 6GB, Python 3.11.9.
**Validation levels:** software (tests, sim server) | algorithmic (repair-set enumeration on synthetic world) | controlled benchmark (real LLM, pilot/full) | real-model results. Sim results are never reported as LLM results.

## Phase 0 status (evidence-based)
| Item | Status | Evidence |
|---|---|---|
| Dataset integrity, 816 unique ids | VERIFIED COMPLETE | p0_audit_data, test_data |
| Model selection (7B) | VERIFIED COMPLETE | foundation gate PASS (scorer v2/pipeline v1) |
| Scorer v3 | VERIFIED COMPLETE (offline) | 57/57 ledger pairs, 109 tests passed |
| Pipeline v2 leak fixes | PARTIALLY COMPLETE | unit tests pass; real-model rerun of `run_foundation.py` pending |
| Fault injection + dependence tiers + NLI | PARTIALLY COMPLETE | sim tests pass; real spaCy/NLI run pending (`p0_build_bundles`) |
| Repair-set enumeration | PARTIALLY COMPLETE | algorithm tests pass; real-model run pending |
| End-to-end test (`test_e2e_phase0.py`) | NOT STARTED (written, never executed; sandbox ran out of memory) | run on laptop |
| Phase 0 GO/NO-GO | BLOCKED on pilot run | `python scripts\run_phase0.py --model primary` |
| Novelty revalidation | VERIFIED COMPLETE for the 10 core PDFs (keyword + section reading); PARTIAL for extras (snippets) | decision NOVELTY PARTIALLY SUPPORTED, see LITERATURE_DATABASE.md |
| Phase 0 pilot 2 (66 queries, 198 bundles) | VERIFIED COMPLETE | GO, all gates pass; 111 tests pass on the user's machine; commit b7780c3 |

## Limitations
Pipeline accuracy 0.90 vs 0.99 single-pass (arbiter sees one-line findings). Greedy decoding not bit-exact (finding agreement 0.94). Gold concentration (top-2 answers ~60%) handled by per-gold cap 0.20. Labels for scorer review were made by an LLM (disclosed in DECISIONS.md).
**Next milestone:** Phase 0 decision from the pilot run (see NEXT_ACTION.md).


## Authoritative problem definition (scope update 2026-12-21; supersedes wording above, nothing else discarded)
**Problem:** in parallel multi-agent RAG (3 specialists + 1 arbiter) blame for a wrong answer is not a single-answer problem. Leave-one-out (LOO) removes one unit; if the same false claim sits in several snippets, removing one changes nothing -> attribution ambiguity. Repairs may need several dependent units together, and alternative minimal repair sets can exist.
**C1 Set-valued ground truth:** all inclusion-minimal repair sets, by exhaustive 2^|F| testing (|F| <= 6). Distinguish inclusion-minimal from minimum-cardinality; keep alternatives; verify no proper subset repairs; intervention semantics = restore the original (correct) fact in a faulty unit, used consistently.
**C2 Controlled dependence benchmark (MultiHop-RAG):** D0/D1/D2 = false claim in 1/2/3 snippets (paraphrased copies, two-way NLI). Same-type entity substitution. Record: original/injected evidence, transformation, gold and replacement entity, provenance, tier, repair sets. NLI agreement does NOT prove source dependence: this is controlled CONTENT REDUNDANCY / semantic dependence, not independently established source dependence; do not claim otherwise.
**C3 Cluster-level search (ddmin-inspired):** group dependent units, intervene on groups, recover minimal sets incl. alternatives, fewer ACTUAL pipeline calls than brute force (measure calls, not theoretical operations).
**Hypothesis (not a result):** LOO and single-unit baselines degrade as dependence grows; cluster-level search recovers the minimal sets with fewer pipeline calls. Phase 0 tests whether the effect exists.
**Core literature (PDFs in research.zip, to sit in the existing literature directory):** AgenticRAG-FP 2608.20627; EDGE 2609.01360; ContextCite 2409.00729; AttriBoT 2411.15102; Who&When 2505.00212; MAST 2503.13657; MultiHop-RAG 2401.15391; Data Shapley 1904.02868; Zeller & Hildebrandt TSE 2002; Doctor-RAG 2604.00865. Verify bibliographic data from the full text; extra papers only for a specific missing comparison.

## Pipeline history (2026-12)
v1 acc 0.90 (leak-inflated) -> v2 (leaks closed) 0.763 -> v3 (looser NONE prompt) 0.63 -> raw probe: genuine "NONE" (2 tokens), not a bug -> v4 `always_ent` prompt (no NONE option, arbiter filters): dev[0,60) 0.900, hold-out[300,400) 0.890 under a pre-declared rule (round-2 relaxation disclosed, DECISIONS D12). Foundation rerun under v4 pending.

## Status 2026-12-22
Phase 0: **CONDITIONAL GO -> proceed to Phase 1** (pilot GO; novelty PARTIALLY SUPPORTED; label stability 0.85 is at threshold; selection effects disclosed in DECISIONS D13).
Pilot numbers (66 queries, qwen2.5:7b, pipeline v4, scorer v3): D0/D1/D2 failed bundles 63/55/64; LOO success 1.00/0.38/0.20; ambiguity 0/0.62/0.95; base-fail 0.035; paraphrase valid 0.954; monotone violations 0.0275; label stability 0.85 (n=20).
Warning: D0 LOO=1.0 and D2 ambiguity are partly by construction; the scientific tests are Phase 1 baselines and Phase 2-3 induced clusters.

## Phase 1 pilot readout (2026-12-22)
LOO-restore exact: 1.00 / .87 / .56 (D0/D1/D2); H1 PASS but weaker than the Phase 0 loo_success (.38/.20) suggested: LOO works when repairs are OR-redundant, fails on joint repairs (0/14) and size>=2 minimal sets. Shapley-greedy returns a valid, usually minimum-size repair (valid 1.00, min_card_hit .94 at D2) at ~brute-force cost (7.91 vs 8 calls) but cannot represent alternatives. 7B judge poor (D0 .38). Efficiency claim has no headroom yet (max brute force 8). The method must therefore win on (a) exact family recovery incl. alternatives and (b) calls, against Shapley/LOO.
