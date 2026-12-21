# EXPERIMENT_LOG (real outputs only; append after each run)
## 2026-12 foundation, qwen2.5:7b (scorer v2, pipeline v1) - user's terminal run
with evidence 0.9939; closed-book 0.4093; evidence-dependent pool 479; pipeline acc 0.9033 (n=300, single-pass 0.99); P(NONE|distractors only) 0.9756; P(NONE|slice has gold) 0.306; answer agreement 1.00 (n=100, 3 reps); finding agreement 0.94; ~3.47 s/pipeline run. Foundation gate PASS. qwen2.5:3b: 0.97 with evidence, ineligible (<0.98).
## Offline software validation (sandbox, sim world, NOT LLM results)
109 unit/integration tests passed. e2e test unexecuted.
## Pending
Foundation rerun under scorer v3/pipeline v2; Phase 0 pilot (80 queries, 3 tiers).

## 2026-12-21 Phase 0 pilot 2 (qwen2.5:7b, pipeline v4, scorer v3, bench single_support+prescreen) - user's terminal
Funnel: 816 inference, 482 closed-book wrong, 106 clean_pipeline_wrong, 239 gold_type_unknown, 5 conjunctive, 18 copy failures, 47 gold-cap; kept 66/80 -> 198 bundles; pairs valid 352/369; leaks 0.
Tier D0/D1/D2: valid 66/59/66; failed 63/55/64; absorbed 3/4/2; yield .955/.932/.970; ambiguity 0/.618/.953; LOO success 1.0/.382/.203; regimes D1 {unique_singleton 21, unique_joint 7, multiple 27}, D2 {unique_singleton 3, unique_joint 7, multiple 54}.
Gates: base_fail .0354, paraphrase .954, monotone .0275, label stability .85 (n=20), single-fault baseline drop .797. DECISION: GO. Pilot 1 (exactly_one, 15 queries) archived in results/archive_pilot1: FIX (base_fail .40).
Pipeline history: v1 .9033 (leaky) -> v2 .7633 -> v3 .63 -> v4 .9033 (always_ent; dev .900, hold-out .890); foundation PASS, repeat answer agreement .99, whole-pipeline agreement .81.
111 tests pass (user's machine).
