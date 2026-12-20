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
| Novelty revalidation | PARTIALLY COMPLETE | see LITERATURE_DATABASE.md; two papers read in full, rest abstract-only |

## Limitations
Pipeline accuracy 0.90 vs 0.99 single-pass (arbiter sees one-line findings). Greedy decoding not bit-exact (finding agreement 0.94). Gold concentration (top-2 answers ~60%) handled by per-gold cap 0.20. Labels for scorer review were made by an LLM (disclosed in DECISIONS.md).
**Next milestone:** Phase 0 decision from the pilot run (see NEXT_ACTION.md).
