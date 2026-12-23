# PROJECT DIGEST (generated 2026-12-23 11:41)

## Git history (latest 80)
```
57175cc C1: gate amendment (D24), redundancy analysis
c318870 C1 v0: agentic pipeline, enumeration, gate (spec committed before run)
4ea9d42 C1 chosen (D21) + structure probe
d4d2aae Direction A rejected (D19) + aggregation-rule test (pre-declared)
29038c8 Novelty reset (D18) + mechanism analysis
7f29745 Phase 2 outcome logged (D16) + noise audit
637eb2f Phase 2 spec v1 + search methods (pre-registered)
b938357 Log stress-scale Phase 1 results
a043e1b D3 stress tier, per-scale config (D14)
697ac16 Phase 1 pilot readout + correction of the Phase 0 LOO reading
af4256d Phase 1 baselines per spec v1 (judge prompt frozen)
f205264 Phase 1 spec v1 (pre-registered): oracle-correction semantics, baselines, metrics, H1-H3
81ed944 Novelty audit: PARTIALLY SUPPORTED; Phase 0 -> conditional GO
b7780c3 Phase 0 pilot 2: GO (66 queries, 198 bundles) + e2e test
449c16a Phase 0 pilot 2: GO (66 queries, 198 bundles)
5fb4648 D13: single_support construction + clean pre-screen
6869f90 Pipeline v4: always_ent specialist prompt (D12)
aa18d30 Pipeline v3: specialists report partial entity-naming findings
9394426 Phase 0 v4: pre-registered gates, pipeline v2, scorer v3
51d694b Foundation gate PASS for qwen2.5:7b
885f443 Foundation v3: scorer v2, per-model runner, cleanup
20aa89f Foundation v3: scorer v2, per-model runner, cleanup
43df59b Phase 0 check
a3a1b57 Foundation gate tooling
9313c3b P0.2 results; pre-register pipeline.yaml
32f862d Pre-register scoring rule
3fbe8ee P0.1 data audit
37bef3f R2: Ollama backend, 127.0.0.1 fix, smoke manifests
e2cc4cb R1 resources, R2 llm layer, rag layout and migration
```

## Decisions
- ## D14 (2026-12-22) Phase 1 open decisions resolved by default (user did not object; reversible, free)
- ## D15 (2026-12-22) Phase 2 design
- ## D16 (2026-12-22) Outcome of Phase 2 spec v1
- ## D17 (2026-12-22) After the noise audit: proposed reframing (awaiting user approval)
- ## D18 (2026-12-22) Direction reset requested by user; D17 reframing withdrawn
- ## D19 (2026-12-22) Direction A (non-monotone mechanism) rejected; aggregation-rule hypothesis next
- ## D20 (2026-12-22) Aggregation hypothesis dropped; research direction reset via gap analysis (docs/GAP_ANALYSIS.md)
- ## D21 (2026-12-22) C1 chosen by user; premise risk found before building
- ## D22 (2026-12-22) C1 premise fails on MultiHop-RAG
- ## D23 (2026-12-22) C1 v0 built: agentic pipeline + enumeration + feasibility gate
- ## D24 (2026-12-23) C1 gate result and an amendment disclosed after seeing it
- ## D25 (2026-12-23) Redundancy hypothesis not supported by first look
- ## D26 (2026-12-23) User-requested reset: inspect, clean, digest, reproduce baselines, then innovate

## Experiments (heading + first lines)
- ## 2026-12 foundation, qwen2.5:7b (scorer v2, pipeline v1) - user's terminal run | with evidence 0.9939; closed-book 0.4093; evidence-dependent pool 479; pipeline acc 0.9033 (n=300, single-pass 0.99); P(NONE|distractors only) 0.9756; P(NONE|slice has gold) 0.306; answer agreement 1.00 (n=100, 3 reps); finding agreement 0.94; ~3.47 s/pipeline run. Foundation gate PASS. qwen2.5:3b: 0.97 with evidence, ineligible (<0.98
- ## Offline software validation (sandbox, sim world, NOT LLM results) | 109 unit/integration tests passed. e2e test unexecuted. | ## Pending
- ## Pending | Foundation rerun under scorer v3/pipeline v2; Phase 0 pilot (80 queries, 3 tiers).
- ## 2026-12-21 Phase 0 pilot 2 (qwen2.5:7b, pipeline v4, scorer v3, bench single_support+prescreen) - user's terminal | Funnel: 816 inference, 482 closed-book wrong, 106 clean_pipeline_wrong, 239 gold_type_unknown, 5 conjunctive, 18 copy failures, 47 gold-cap; kept 66/80 -> 198 bundles; pairs valid 352/369; leaks 0. | Tier D0/D1/D2: valid 66/59/66; failed 63/55/64; absorbed 3/4/2; yield .955/.932/.970; ambiguity 0/.61
- ## 2026-12-22 Phase 1 baselines on the pilot (qwen2.5:7b, spec v1) - user's terminal | Exact family match D0/D1/D2: LOO-restore 1.00/.87/.56; Shapley-B10 1.00/.51/.16; LLM judge .38/.09/.02; predict-all 1.00/.13/.05; random-single 1.00/.22/.05. valid: Shapley 1.00 everywhere, LOO 1.00/.87/.72, judge .56/.80/.83. min_card_hit: Shapley 1.00/1.00/.94, LOO 1.00/.87/.72. Calls: LOO 1/2/3, Shapley 2/4/7.91, brute force 2/4
- ## 2026-12-22 breakdown (user terminal, pilot) | Failed bundles: D1 55 (27 alternatives, 21 single family, 7 min-size>=2), D2 64 (43 alternatives + 3 single at min-size 1; 11 alternatives + 7 single at min-size>=2). LOO exact: D1 size1 1.00 / size2+ 0.00 (n=7); D2 size1 0.78 / size2+ 0.00 (n=18). Shapley exact: D1 size1 0.44 (= share of single-family bundles), size2+ 1.00; D2 size1 0.07, size2+ 0.39. Judge: size1 0.0
- ## 2026-12-22 stress scale (D0-D3, qwen2.5:7b, user terminal; commit a043e1b code) | Reproducibility: D0-D2 tier tables identical to the pilot (cache + frozen prompts 0-3). D3 built for 44 of 66 queries (22 lost to copy validity: nli/length/identical), 39 failed bundles, all regime 'multiple', ambiguity 1.0. Phase 0 gates GO (label stability 0.90, n=20; monotone violations 0.1267 vs 0.15 limit). | Exact family D3: LO
- ## 2026-12-22 Phase 2 search on the stress enumeration (spec v1, commit 637eb2f; user terminal) | Non-monotone/monotone failed bundles: D0 0/63, D1 0/55, D2 5/59, D3 23/16. Exact (all bundles) D3: levelwise 1.00, loo_pairs .90, ddmin_enum .85, random_cluster .79, cluster_ddmin_enum .72, LOO .46, Shapley 0, ddmin_one 0. On monotone bundles ddmin variants and loo_pairs are 1.00 at D3. Mean calls D3: LOO 6, ddmin_one 6.
- ## 2026-12-22 noise audit of non-monotone bundles (uncached reruns; user terminal; commit 7f29745) | 12 bundles (first 12 by id of the 28 non-monotone failed ones: 9 D3, 3 D2) x 2 reruns, ~6050 s. Mean state flip rate vs first run 0.021. Share of first-run violations reproduced 0.88 (per bundle 0.20-1.00; e.g. 43fd8db77a:D3 34/34 in both reruns). Reruns still non-monotone 24/24. Reruns with an IDENTICAL minimal-set f
- ## 2026-12-22 mechanism analysis of non-monotone repair (stored data; user terminal; commit 29038c8) | Single-unit additions to a repairing state that break it: D2 5/357 = 1.4%, D3 139/5214 = 2.7%, flat across added-unit type (copy/target, same/new slice, target slice or not: 1-4%). Correct rate by #restored k at D3: .00 .43 .65 .81 .91 .97 1.00 (smooth, threshold-like). Failing states answer 'other' (not the injecte
- ## 2026-12-22 aggregation-rule test (stored data; commit d4d2aae) | State accuracy / family-exact: D1 best any_restored .841/.49 (majority class .655); D2 best any_restored .756/.30 (majority .721); D3 best slice_any_majority .802/.00 and any_restored .781/.18 (majority .792). Declared bar (>=.90 state, >=.60 family at D2 and D3) NOT met -> hypothesis dropped.
- ## 2026-12-22 C1 structure probe (user terminal; commit 4ea9d42) | inference n=816 (#evidence 2:103, 3:315, 4:398): 63% have a low-overlap fact, 50% a 'bridge candidate'; comparison 34%/10%; temporal 61%/37%. READING THE EXAMPLES: all 8 are PARALLEL clue sets about one entity (Sam Bankman-Fried x4, Google x3, Tyreek Hill, sportsbooks): each fact is an independent clue, no fact needs another's answer. The lexical prox
- ## 2026-12-23 C1 gate, first run (user terminal; commit c318870; qwen2.5:7b; MuSiQue dev sha256 15fa63794d18a94c) | Tried 150 of 759 eligible 3-hop questions in 1342 s: closed_book_correct 10, clean_wrong 100, usable 40 (clean agent accuracy among tried-and-not-closed-book ~ 0.29). Single faults: hop1 failed 6 / absorbed 34; hop2 8 / 32; hop3 35 / 5. Pairs: 1+2 12/28; 1+3 36/4; 2+3 36/4. Triple 37/3. Regimes of faile

## Report headlines
- C1_GATE_qwen2.5_7b.md (1 KB): # C1 GATE (agentic multi-hop RAG, MuSiQue-Ans dev, 3-hop) || | config (faulty hops) | n | failed | absorbed | regimes (failed) | usable questions needed for >= 20 failed | || **GATE DECISION: NO-GO** (GO = every cell has >= 20 failed trajectories)
- model_choice.json (2 KB): "foundation_gate": "PASS", || "pipeline_accuracy_min": 0.9, || "foundation_gate": "PASS", || "pipeline_accuracy": 0.9033, || "foundation_gate": "FAIL",
- p0_bundles_qwen2.5_7b_pilot.json (1 KB): "tier_build_failed:invalid_copy:nli": 12, || "tier_build_failed:invalid_copy:entity_check": 5, || "tier_build_failed:invalid_copy:duplicate_copies": 1,
- p0_bundles_qwen2.5_7b_stress.json (1 KB): "tier_build_failed:invalid_copy:nli": 57, || "tier_build_failed:invalid_copy:length": 7, || "tier_build_failed:invalid_copy:identical": 14, || "tier_build_failed:invalid_copy:entity_check": 7, || "tier_build_failed:invalid_copy:duplicate_copies": 1,
- p0_data_audit.json (2 KB): 
- phase0_decision_qwen2.5_7b_pilot.json (4 KB): "decision": { || "decision": "GO", || "base_fail_rate": { || "failed_in_D0": { || "failed_in_D1": {
- phase0_decision_qwen2.5_7b_stress.json (4 KB): "decision": { || "decision": "GO", || "base_fail_rate": { || "failed_in_D0": { || "failed_in_D1": {
- PHASE0_REPORT.md (3 KB): ## Decision: **GO** || | tier | bundles | base-fail | valid | failed | absorbed | yield | ambiguity | LOO success | regimes | || ## Gate checks || | base_fail_rate | 0.0372 | <= 0.35 | True | || | failed_in_D0 | 63 | >= 20 | True |
- PHASE1_BASELINES_qwen2.5_7b_pilot.md (4 KB): Scored on bundles with status `failed`; bootstrap = query-level, 10,000 resamples, 95% percentile intervals. || Status counts: D0: absorbed=3, failed=63; D1: absorbed=4, base_fail=7, failed=55; D2: absorbed=2, failed=64 || ## exact || ## exact match by regime (D1+D2 pooled) || - H1 LOO exact D0 - D2 = 0.45 [0.32,0.58] (need >= 0.30, lower bound > 0): **PASS**
- PHASE1_BASELINES_qwen2.5_7b_stress.md (4 KB): Scored on bundles with status `failed`; bootstrap = query-level, 10,000 resamples, 95% percentile intervals. || Status counts: D0: absorbed=3, failed=63; D1: absorbed=4, base_fail=7, failed=55; D2: absorbed=2, failed=64; D3: absorbed=3, base_fail=2, failed=39 || ## exact || ## exact match by regime (dependent tiers pooled) || - H1 LOO exact D0 - D2 = 0.45 [0.32,0.58] (need >= 0.30, lower bound > 0): **PASS**
- PHASE2_SEARCH_qwen2.5_7b_stress.md (6 KB): Failed bundles only; clusters = fault units sharing a specialist slice; bootstrap = query-level, 10,000 resamples, 95% intervals. || ## exact (all failed bundles) || ## recall (all failed bundles) || ## valid (all failed bundles) || ## exact on monotone bundles only

## Result tables
- results/tables/.gitkeep (0 KB)
- results/tables/audit_dev_v1_key.csv (2 KB)
- results/tables/audit_dev_v1_labeled.csv (19 KB)
- results/tables/audit_dev_v1_report.json (9 KB)
- results/tables/c1_enum_qwen2.5_7b.jsonl (245 KB)
- results/tables/p0_2_clean_accuracy_qwen2.5_3b.json (1 KB)
- results/tables/p0_2_clean_accuracy_qwen2.5_7b.json (1 KB)
- results/tables/p0_2_rows_qwen2.5_3b.jsonl (445 KB)
- results/tables/p0_2_rows_qwen2.5_7b.jsonl (443 KB)
- results/tables/p0_3_determinism_qwen2.5_3b.json (0 KB)
- results/tables/p0_3_determinism_qwen2.5_7b.json (12 KB)
- results/tables/p0_3_pipeline_clean_qwen2.5_7b.json (1 KB)
- results/tables/p0_3_rows_qwen2.5_7b.jsonl (392 KB)
- results/tables/p0_enum_qwen2.5_7b_pilot.jsonl (644 KB)
- results/tables/p0_enum_qwen2.5_7b_stress.jsonl (2480 KB)
- results/tables/p0_retest_qwen2.5_7b_pilot.json (6 KB)
- results/tables/p0_retest_qwen2.5_7b_stress.json (8 KB)
- results/tables/p1_baselines_qwen2.5_7b_pilot.jsonl (381 KB)
- results/tables/p1_baselines_qwen2.5_7b_stress.jsonl (494 KB)
- results/tables/p2_noise_audit_qwen2.5_7b_stress.json (4 KB)
- results/tables/p2_search_qwen2.5_7b_stress.jsonl (654 KB)
- results/tables/scorer_review_ledger.csv (6 KB)
- results/tables/scorer_review_qwen2.5_3b.json (3 KB)
- results/tables/scorer_review_qwen2.5_7b.json (1 KB)

## Configs
- configs/bench.yaml
- configs/c1.yaml
- configs/gates/foundation.yaml
- configs/gates/model_selection.yaml
- configs/gates/phase0.yaml
- configs/models.yaml
- configs/pipeline.yaml
- configs/scoring.yaml

## Modules
- src/rsets/__init__.py
- src/rsets/agent_rag.py
- src/rsets/aggregation.py
- src/rsets/audit.py
- src/rsets/baselines.py
- src/rsets/bundles.py
- src/rsets/c1.py
- src/rsets/config.py
- src/rsets/data.py
- src/rsets/entities.py
- src/rsets/foundation.py
- src/rsets/llm.py
- src/rsets/mechanism.py
- src/rsets/musique.py
- src/rsets/nli.py
- src/rsets/noise.py
- src/rsets/p1_metrics.py
- src/rsets/phase0.py
- src/rsets/pipeline.py
- src/rsets/repair_sets.py
- src/rsets/scorer_review.py
- src/rsets/scoring.py
- src/rsets/search.py
- src/rsets/selection.py
- src/rsets/stats.py
