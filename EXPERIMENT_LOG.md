# EXPERIMENT_LOG (real outputs only; append after each run)
## 2026-12 foundation, qwen2.5:7b (scorer v2, pipeline v1) - user's terminal run
with evidence 0.9939; closed-book 0.4093; evidence-dependent pool 479; pipeline acc 0.9033 (n=300, single-pass 0.99); P(NONE|distractors only) 0.9756; P(NONE|slice has gold) 0.306; answer agreement 1.00 (n=100, 3 reps); finding agreement 0.94; ~3.47 s/pipeline run. Foundation gate PASS. qwen2.5:3b: 0.97 with evidence, ineligible (<0.98).
## Offline software validation (sandbox, sim world, NOT LLM results)
109 unit/integration tests passed. e2e test unexecuted.
## Pending
Foundation rerun under scorer v3/pipeline v2; Phase 0 pilot (80 queries, 3 tiers).
