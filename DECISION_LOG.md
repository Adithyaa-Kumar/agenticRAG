# DECISION_LOG
See docs/DECISIONS.md for D1-D10 with evidence. Newest: D9 pipeline v2 leak fixes, D10 pre-registered Phase 0 gates.

- 2026-12-22 Novelty: PARTIALLY SUPPORTED (LITERATURE_DATABASE.md). Drop the fault taxonomy as a contribution; position against HP actual causality/overdetermination, MP-Bench, RISE, ContextCite C.4; method claim conditional on induced clusters.
- 2026-12-22 Phase 0 pilot 2: GO (D13 construction). Proceed to Phase 1.
- 2026-12-22 Phase 1 spec v1 written (docs/PHASE1_SPEC.md): oracle-correction semantics, frozen-hop collapses to LOO in this topology, H1-H3 pre-registered, supply cap (~110 queries) and |F|<=3 efficiency headroom flagged.
- 2026-12-22 Phase 1 baselines implemented per spec v1 (src/rsets/baselines.py, p1_metrics.py, scripts/p1_baselines.py, configs/judge_prompt.txt). Judge prompt frozen before any judge run. Methods are lookups into the stored enumeration.
