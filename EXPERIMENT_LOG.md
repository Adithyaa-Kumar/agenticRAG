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

## 2026-12-22 aggregation-rule test (stored data; commit d4d2aae)
State accuracy / family-exact: D1 best any_restored .841/.49 (majority class .655); D2 best any_restored .756/.30 (majority .721); D3 best slice_any_majority .802/.00 and any_restored .781/.18 (majority .792). Declared bar (>=.90 state, >=.60 family at D2 and D3) NOT met -> hypothesis dropped.

## 2026-12-22 C1 structure probe (user terminal; commit 4ea9d42)
inference n=816 (#evidence 2:103, 3:315, 4:398): 63% have a low-overlap fact, 50% a 'bridge candidate'; comparison 34%/10%; temporal 61%/37%. READING THE EXAMPLES: all 8 are PARALLEL clue sets about one entity (Sam Bankman-Fried x4, Google x3, Tyreek Hill, sportsbooks): each fact is an independent clue, no fact needs another's answer. The lexical proxy overcounts 'bridges' (low overlap just means the clue is worded differently from the question). Declared rule (examples read as parallel) -> C1 (propagation across hops) is NOT viable on MultiHop-RAG.

## 2026-12-23 C1 gate, first run (user terminal; commit c318870; qwen2.5:7b; MuSiQue dev sha256 15fa63794d18a94c)
Tried 150 of 759 eligible 3-hop questions in 1342 s: closed_book_correct 10, clean_wrong 100, usable 40 (clean agent accuracy among tried-and-not-closed-book ~ 0.29). Single faults: hop1 failed 6 / absorbed 34; hop2 8 / 32; hop3 35 / 5. Pairs: 1+2 12/28; 1+3 36/4; 2+3 36/4. Triple 37/3. Regimes of failed: pairs 1+3 and 2+3 mostly unique_singleton (32/36, 30/36: the hop-3 fault alone is the minimal set), 1+2 and 1+2+3 contain 4 'multiple'. Decision by the declared rule: NO-GO (hop1 needs 134 usable > 3x40). Observation: early-hop faults are healed (85%/80%) while the final-hop fault derails (88%), matching AgenticRAG-FP's pooled recovery pattern (0.71/0.70/0.27 by depth). Hypothesis (post hoc): bridge answers are stated twice (answer of hop h, subject of hop h+1), so faults on redundantly stated facts are absorbed. 

## 2026-12-23 redundancy analysis on the n=40 gate data (user terminal; commit 57175cc)
Absorbed rate of a single fault: hop1 redundant 34/40 (no non-redundant cases); hop2 redundant 26/32 = .81 vs not redundant 6/8 = .75; hop3 redundant 0/1 vs not 5/39 = .13; pooled redundant 60/73 = .82 vs not 11/47 = .23 (Fisher p<.0001); hops 1-2, answer stated in next hop paragraph: yes 52/62 = .84 vs no 14/18 = .78.
CORRECTION: the pooled contrast is CONFOUNDED by hop position (redundant == bridging hops, non-redundant == final hop). Within hops the difference is small and untested at this n (hop2 .81 vs .75, n=8; hops1-2 .84 vs .78, n=18). The redundancy hypothesis is NOT supported by this data; the p-value must not be quoted. Next: was the corrupted paragraph read at all (bypass) -> scripts/c1_read.py.
Run problem: second `c1_gate.py --n 600` replayed the 150 cached questions in 2 s then hit ConnectionRefused (10061) on the first uncached call: Ollama stopped responding. Cache is intact; rerun after checking `ollama ps`.

## 2026-12-23/24 Instrument qualification and Stage C (fresh mode, qwen2.5:7b, MuSiQue-Ans dev 3-hop, agent v1)
- Stage B structural audit (no model): C1 v1 pooled k>=2 last_hop 0.74 vs leave-one-out 0.79; v2 0.46 vs 0.55.
- Stage A replay certificate (warm server, 200 prompts, 5 passes): identical in all passes 0.825 (NOT-CERTIFIED); r4 after restart == r1 exactly; warm repeat 0.925, shuffled 0.855, threaded 0.870.
- Stage A2: nonce 0.88 (NOT-CERTIFIED; prefix sharing refuted); fresh (unload per request) 0.995 CERTIFIED-EXACT, ~6.2 s/call (9.5x slower).
- Stage C (150 tried, 41 usable; funnel eligible 759 / clean_wrong 99 / closed_book_correct 10; 17750 s): recovery hop1/2/3 = 0.80 / 0.78 / 0.12 (AgenticRAG-FP pooled 0.71 / 0.70 / 0.27). Failed cases n = 8 / 9 / 36.
  exact-hop accuracy hop1/hop2/hop3: coverage 0.88/0.00/0.03; judge_aao 0.00/0.33/0.53; judge_sbs 0.25/0.44/0.06; judge_bin 0.00/0.11/0.83; probe_frozen_b3 0.12/0.22/0.97; probe_regen_b3 1.00/1.00/1.00 (b2: hop 3 censored).
  C1 PASS, C2 PASS, C3 MISS (judge_bin 0.83 at hop 3). Reading: judge_bin behaves like a 'hop 3' prior (0.00/0.11/0.83) and hop 3 is the injected hop in 36/53 failures; judge styles disagree by prompt (sbs 0.06 vs bin 0.83 at hop 3). Frozen-hop repair fails at early hops (0.12/0.22, n = 8/9) while regeneration repairs them: the later retrieval path depends on the corrupted early evidence, i.e. downstream dependence exists in v1 (the spec expected none). Small n at hops 1-2.

## 2026-12-24 Stage D run (stage_d.py --model primary --n 250 --target 40)
Stopped at 175 tried when 40 valid reached; 14107 s. Funnel: eligible 759, clean_wrong 113, valid 40, closed_book_correct 15, clean_with_mirrors_wrong 3, mirror_length 6, mirror_nli 1. Decision STAGE-D-PASS. Output: results/tables/stage_d_enum_qwen2.5_7b__fresh.jsonl, reports/STAGE_D_qwen2.5_7b__fresh.md.

## 2026-12-24 E-tau on Stage D table
k=3 failed n=37: tau {1: 35, 2: 1, 3: 1}; classes any_clean 0.38 [0.22,0.54], some_singletons 0.57 [0.41,0.73], joint 0.05 [0.00,0.14]; symmetric count-threshold 0.41 [0.24,0.57]; copies read in the all-corrupt run {1: 2, 2: 4, 3: 31}. k=2 failed n=16: tau {1: 14, 2: 2}; joint 0.12 [0.00,0.31].

## 2026-12-24 Stage F pilot, hop 2, 3 copies (stage_d.py --hop 2 --copies 3 --n 40 --target 10)
40 tried, 7 valid, failed 0/7 at every k, 1506 s. Output: results/tables/stage_d_enum_qwen2.5_7b__fresh_h2_c3.jsonl, reports/STAGE_D_qwen2.5_7b__fresh_h2_c3.md. Decision PILOT-ONLY; R2 -> stop at hop 2.

## 2026-12-25 Stage F pilot, hop 1, 3 copies (stage_d.py --hop 1 --copies 3 --n 40 --target 10)
40 tried, 9 valid, failed 1/9, 1/9, 4/9 at k=1, 2, 3; 5938 s (stall between 30 and 35 tried). Output: results/tables/stage_d_enum_qwen2.5_7b__fresh_h1_c3.jsonl, reports/STAGE_D_qwen2.5_7b__fresh_h1_c3.md. Decision PILOT-ONLY; R2 met; R1 -> target 30.

## 2026-12-25 Stage F, hop 1, 3 copies, full run (stage_d.py --hop 1 --copies 3 --n 250 --target 30)
139 tried, 30 valid, failed 3/4/9 of 30 at k=1/2/3, 5634 s. Output: results/tables/stage_d_enum_qwen2.5_7b__fresh_h1_c3.jsonl (appended), reports/STAGE_D_qwen2.5_7b__fresh_h1_c3.md. Printed STAGE-D-FAIL = inherited D2 only; H3 underpowered (9 < 15). Amendment A1 in D42.

## 2026-12-25 Audit, no model calls
scripts/leakage_audit.py and scripts/stage_g.py --dry on the 1,000-question HippoRAG subset: strict typing builds 22 of 315 eligible questions. 169 tests pass. Stage G has not been run with a model.

## 2026-12-26 Stage G pilot + full leakage audit
reports/STAGE_G_qwen2.5_7b__fresh.md (PILOT-STOP), reports/LEAKAGE_AUDIT.md (759 questions). Stage H not yet run.

## 2026-12-26 Reproduction of arXiv 2606.21553, level 1
scripts/reproduce_ablation_paper.py --check : 10/10 systems match the published EM and F1. Level 2 not yet run.

## Phase 3 (2026-12-27): evidence x prompt swap, arXiv 2606.21553
qwen2.5:7b, 3 disjoint samples x 500, 6,500 calls, about 3.1 s each. EM: plain/plain 43.7, plain/agent 57.5, agent/plain 41.1, agent/agent 56.8 (evidence/prompt). Evidence effect -0.7 [-2.7, 1.2], prompt effect +13.8 [11.5, 16.1]. Report: reports/REPRO_2606_21553.md. Command: python scripts/reproduce_ablation_paper.py

## Phase 5 (2026-12-27): evidence repair without a model
python scripts/pair_repair.py --check. Held-out half, 2,500 questions, ten systems. Plain RAG 74.7 -> 89.2, best agent 68.5 -> 85.8. Report: reports/PAIR_REPAIR_EVIDENCE.md. The answer run has not been done; stand-in server outputs were deleted.

## Phase 5 (2026-12-27): answers from repaired evidence
python scripts/pair_repair.py, 5,183 calls, about 4.6 s each. EM: plain RAG 57.5 -> 62.1, best agent 56.8 -> 62.3. Verdict SURVIVES. Report: reports/PAIR_REPAIR.md. Raw answers: results/tables/pair_repair_qwen2.5_7b.jsonl.

## Wider test, evidence only (2026-12-27)
BM25 top 10 as the start. 2WikiMultiHopQA: 40.9 -> 64.3 (KNIT-like 44.7, best possible inside the top 30 48.1). MuSiQue: 16.5 -> 22.2 (19.5, 28.3). Answers and hybrid search: not run yet. Stand-in outputs were deleted.

## Wider test, answers (2026-12-28)
python scripts/pair_repair_wide.py, 5,949 calls, about 4.7 s each. 2WikiMultiHopQA EM 28.2 -> 34.8, MuSiQue 16.4 -> 18.0; KNIT-like 29.3 and 15.6. Report: reports/WIDE_TEST_qwen2.5_7b.md.

## Second model and final check (2026-12-28)
python scripts/pair_repair_wide.py --short --model llama3.1:8b. 2WikiMultiHopQA EM 25.8 -> 29.3, MuSiQue 15.9 -> 15.7. All results: python scripts/reproduce_all.py.

## Attempt 3, stage 1 (2026-12-28)
python scripts/repair_set.py, 146 new calls. KILLED: -2.1 [-6.0, 1.7]. reproduce_all.py on the laptop: 78 of 78.

## Attempt 4, stage 1 (2026-12-28)
python scripts/chain_reader.py, 754 new calls. EM with reasoning first: 61.5 (hybrid search), 71.4 (repair set), 80.4 (missing gold inserted, 112 questions).

## Attempt 4, final test, part 2wiki (2026-12-29)
python scripts/answer_order.py --part 2wiki, qwen2.5:7b, 736 questions, 4,946 calls at about 4.2 s. No unfinished or empty answers; 6 changes did not fit.

## Attempt 4, final test, part hotpot (2026-12-29)
python scripts/answer_order.py --part hotpot, qwen2.5:7b, 998 questions, 4,796 calls at 4.2 s. One unfinished and one empty answer per answer-first cell, one empty per reasoning-first cell; scored as wrong.

## Breakdown by question type from saved answers (2026-12-29)
python scripts/answer_order.py --part 2wiki --saved, no calls. PairRepair on 736 unused questions: +5.8 [3.9, 7.9] and +6.1 [3.8, 8.4]. This row was added after the verdicts; the method itself was frozen.

## Check of scripts/pair_repair_wiki.py (2026-12-30, workspace, not a result)
Same outcome as scripts/pair_repair.py in 4,998 of 5,000 cases on the paper's corpus. With 5,233,329 stand-in passages: index built in 8 minutes, 4.4 GB on disk, about 1.2 GB of memory, 1.4 to 4.6 s per case.

## Attempt 4, second model (2026-12-30)
python scripts/answer_order.py --part 2wiki --short --model llama3.1:8b, 736 questions, 2,616 calls at 7.5 s. 5 to 9 unfinished answers per cell, scored as wrong.

## Attempts 5, 6 and 7, exploration on saved data (2026-12-30, workspace, no model calls)
Rows 39 to 41 of reports/RUN_HISTORY.md. Also checked: 41 agent-prompt answers of Phase 3 are the word "low" (the confidence value written into the answer field). The model really wrote it and the paper's released answers contain 27 such cases, so scoring is unchanged.

## PairRepair at Wikipedia scale, evidence only (2026-12-30)
python scripts/pair_repair_wiki.py on the laptop: index in 9 minutes, 3.3 GB, 5,940 cases at 0.83 s. File sha256 17a06643f7b863ec1eb76c0d06e8ac6f7db0957a7bea68e84fb203825804e93e. All paper passages and all gold articles are in the snapshot.

## Answers at Wikipedia scale (2026-12-30)
python scripts/wiki_answers.py, qwen2.5:7b, 4,121 calls after the trial at 3.6 to 4.3 s, paused once because of heat and resumed (1,773 calls left). 3 questions left out for length, 6 unfinished answers.

## Nine agent configurations, confirmation (2026-12-30)
python scripts/nine_agents.py on the laptop, no calls. Exploration part equal to the workspace run.

## Prepared, not run (2026-12-30)
scripts/equal_passages.py and answer_order.py --answer-first, tried in the workspace with a stand-in server. equal_passages: crash after 60 calls and resume, --saved, second system, wrong collection refused. The 97.8% search check used all-MiniLM-L6-v2 as ONNX from npm (@maycombhq/embed-model 2.0.0-beta.1); the laptop uses all-minilm in Ollama.

## Wikipedia scale, part B, llama3.1:8b (2026-12-31)
python scripts/wiki_answers.py --part B --model llama3.1:8b --rest 3 --max-temp 78 on the laptop: 1,712 calls at 10.1 s including 3 s of rest, about 4.8 h. No question left out, 12 unfinished answers.

## Second agent study, evidence check (2026-12-31)
python scripts/equal_passages.py --check on the laptop. 7,405 questions, 66,581 articles, 91,350 pieces as stated by the study; no saved passage missing; 97.2% of the saved top 5 found again.

## Second agent study, answers, full agent (2026-12-31)
python scripts/equal_passages.py --rest 2 --max-temp 78 after a trial with --n 5. 3,525 calls at 3.1 s including 2 s of rest, about 3 h. No question left out.

## Second agent study, answers, their best system (2026-12-31)
python scripts/equal_passages.py --system baseline_b --rest 2 --max-temp 81. 3,089 calls at 3.3 s including 2 s of rest, about 2.8 h. The 1,000 answers for 5 passages were reused. No question left out.

## Corrected Title Anchors walk (2026-12-31)
Workspace, all-MiniLM-L6-v2 (ONNX), "title, new line, text". Our HotpotQA graph: 9,811 passages, 55,130 names, 92,835 mentions (paper: 9,765, 54,481, 92,554). scripts/title_anchor_agents.py and scripts/find_names.py tried with a stand-in collection and server: evidence check, crash after 40 calls and resume, saved answers of equal_passages.py found again (0 repeated), missing spaCy environment refused. Whole suite 217 passed.
