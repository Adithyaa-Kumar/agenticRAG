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

## 2026-12-22 Phase 1 baselines on the pilot (qwen2.5:7b, spec v1) - user's terminal
Exact family match D0/D1/D2: LOO-restore 1.00/.87/.56; Shapley-B10 1.00/.51/.16; LLM judge .38/.09/.02; predict-all 1.00/.13/.05; random-single 1.00/.22/.05. valid: Shapley 1.00 everywhere, LOO 1.00/.87/.72, judge .56/.80/.83. min_card_hit: Shapley 1.00/1.00/.94, LOO 1.00/.87/.72. Calls: LOO 1/2/3, Shapley 2/4/7.91, brute force 2/4/8.
By regime (D1+D2): LOO exact unique_singleton 1.00 (n=24), unique_joint 0.00 (n=14), multiple 0.74 (n=81); Shapley 1.00/1.00/0.00; judge 0/.43/0. H1 PASS (D0-D2 = .45 [.32,.58]); H2 PASS (Shapley structurally 0 on multi-alternative bundles; judge .02); H3 NOT YET (max 8 calls); label stability .85 on n=20 NOT MET.
CORRECTION to Phase 0 reading: the Phase 0 `loo_success` (LOO blame set equals ONE minimal set; .38 D1, .20 D2) is stricter than the spec's family-exact metric. In OR-redundant bundles (any single restoration repairs) LOO blames every copy, which IS the exact family. Quote the Phase 1 numbers (.87/.56), not .38/.20. LOO fails mainly on joint-repair bundles and bundles whose smallest repair set has size >= 2.
Judge caveat: same 7B model, single frozen prompt; weak even at D0 (.38), so it is evidence about this judge, not about LLM judges in general.

## 2026-12-22 breakdown (user terminal, pilot)
Failed bundles: D1 55 (27 alternatives, 21 single family, 7 min-size>=2), D2 64 (43 alternatives + 3 single at min-size 1; 11 alternatives + 7 single at min-size>=2). LOO exact: D1 size1 1.00 / size2+ 0.00 (n=7); D2 size1 0.78 / size2+ 0.00 (n=18). Shapley exact: D1 size1 0.44 (= share of single-family bundles), size2+ 1.00; D2 size1 0.07, size2+ 0.39. Judge: size1 0.00 at D1/D2.

## 2026-12-22 stress scale (D0-D3, qwen2.5:7b, user terminal; commit a043e1b code)
Reproducibility: D0-D2 tier tables identical to the pilot (cache + frozen prompts 0-3). D3 built for 44 of 66 queries (22 lost to copy validity: nli/length/identical), 39 failed bundles, all regime 'multiple', ambiguity 1.0. Phase 0 gates GO (label stability 0.90, n=20; monotone violations 0.1267 vs 0.15 limit).
Exact family D3: LOO .46 [.31,.62]; Shapley-B10 .00; judge .00; predict-all .00; random .00. valid: LOO .69, Shapley 1.00. min_card_hit: Shapley .85, LOO .69. Calls D3: LOO 6, Shapley 35.23, brute force 64. H1/H2/H3 PASS; label stability n=20 NOT MET (needs >=40).
Prediction check (D14): LOO falls further - CONFIRMED (.56 -> .46). H3 satisfiable - CONFIRMED. Shapley 'near brute-force cost' - PARTLY WRONG: 35 of 64 (55%), it stops early.

## 2026-12-22 Phase 2 search on the stress enumeration (spec v1, commit 637eb2f; user terminal)
Non-monotone/monotone failed bundles: D0 0/63, D1 0/55, D2 5/59, D3 23/16. Exact (all bundles) D3: levelwise 1.00, loo_pairs .90, ddmin_enum .85, random_cluster .79, cluster_ddmin_enum .72, LOO .46, Shapley 0, ddmin_one 0. On monotone bundles ddmin variants and loo_pairs are 1.00 at D3. Mean calls D3: LOO 6, ddmin_one 6.4, loo_pairs 12.9, levelwise 16.1, random_cluster 19.8, cluster 20.2, ddmin_enum 21.1, Shapley 35.2, brute 64.
Pre-registered checks: H4 PASS (monotone D2/D3 = 1.00), H4b PASS (+.26 [.05,.46] vs LOO), H5a PASS (20.15 <= 32), H5b vs Shapley PASS (-15.1), H5b vs levelwise FAIL (+4.05 [1.41,6.41]), H6 vs ddmin_enum PASS (-.48 [-.93,-.05]), H6 vs random clusters FAIL (+.11 [-.25,.48]).
Reading: the slice-cluster advantage is not distinguishable from random grouping, and levelwise is both exact and cheaper than the proposed method. Per spec section 5 the 'dependence-aware' claim is DROPPED. Note: levelwise exactness is guaranteed by construction against a deterministic stored oracle; it is the calls (16.1 vs 64) that carry information. 59% of D3 bundles are non-monotone: restoring more copies sometimes breaks a repair that fewer copies achieved. Real interaction or noise is unresolved (repeat agreement of the whole pipeline is 0.81) -> noise audit.

## 2026-12-22 noise audit of non-monotone bundles (uncached reruns; user terminal; commit 7f29745)
12 bundles (first 12 by id of the 28 non-monotone failed ones: 9 D3, 3 D2) x 2 reruns, ~6050 s. Mean state flip rate vs first run 0.021. Share of first-run violations reproduced 0.88 (per bundle 0.20-1.00; e.g. 43fd8db77a:D3 34/34 in both reruns). Reruns still non-monotone 24/24. Reruns with an IDENTICAL minimal-set family 14/24 (58%).
Reading: non-monotone repair is mostly REAL (not noise), but small state flips change the exact family in ~42% of reruns on these hardest bundles, so the D3 exact-family label has a noise ceiling of about 0.6 here. Per-tier label stability must be measured on D3 itself (the Phase 0 figure 0.90 used the first 20 failed bundles by id, mostly D0-D2). Caveat: subset not random; mechanism of non-monotonicity untested.

## 2026-12-22 mechanism analysis of non-monotone repair (stored data; user terminal; commit 29038c8)
Single-unit additions to a repairing state that break it: D2 5/357 = 1.4%, D3 139/5214 = 2.7%, flat across added-unit type (copy/target, same/new slice, target slice or not: 1-4%). Correct rate by #restored k at D3: .00 .43 .65 .81 .91 .97 1.00 (smooth, threshold-like). Failing states answer 'other' (not the injected swap entity) in 98/127 violation states and 268/419 ordinary failing states.
Reading: non-monotonicity is NOT a structured 'partial repair hurts' mechanism. It is a ~2-3% per-step idiosyncratic flip rate (same order as the 2.1% rerun flip rate) that, over 64 states and many chains, makes most D3 bundles contain at least one violation. Violations reproduce on rerun because decoding is deterministic for an identical prompt, i.e. prompt-level brittleness, not interaction. Direction A as a mechanism paper is NOT supported. Remaining observation: the repair function looks like a smooth threshold in the number of restored copies -> hypothesis that the arbiter aggregates by (slice-level) majority; tested by p2_aggregation.py (exploratory: generated after seeing data; confirm on the full scale).
