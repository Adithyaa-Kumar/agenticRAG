# AUDIT (Phase 1, 2026-12-26)

**Scope.** Every module in `src/rsets`, the main experiment scripts, configs, logs, reports and result tables in the uploaded repo `agenticRAG-main` (2026-12-25), plus work added since. No code was written or changed. 162 tests pass on the uploaded copy.
**Not checked.** `data/raw`, `refs` and `results/cache` are git-ignored, so I saw only their manifest entries. `results/tables/stage_g_*.jsonl` was not in the upload; Stage G is read from the pasted report. Small helper scripts were skimmed. Leakage by hop was recomputed on your machine over all 759 questions.

## 1. Summary
1. The search, enumeration, caching and statistics code does what it says. **The experiment design failed, not the code.**
2. No published paper was reproduced by running a model. Stage C re-implemented method families on our own setup.
3. Ten directions were tried between 21 and 26 December. None produced a method that beat a simple baseline.
4. The main benchmark (single-paragraph faults on MuSiQue) leaks the answer at hops 1 and 2, so its hop-position results cannot be used as robustness results.
5. The published benchmark we compared against has been **on your disk since 11 December and no experiment script uses it**.

## 2. Bugs and design errors
| ID | Severity | Problem | Evidence |
|---|---|---|---|
| B1 | High | Faults leak. One paragraph is edited, but the clean hop answer is still named in another paragraph for 94% / 91% / 6% of questions at hops 1 / 2 / 3 | `src/rsets/c1.py` `build_faults`; `reports/LEAKAGE_AUDIT.md` |
| B2 | High | Swaps are matched by capital letters and length, not type: "February 7, 2018" became "Arnold Schwarzenegger". 15 of 40 hop-3 swaps differ in kind from the answer. Hop-3 failures adopted the swap in 19/22 same-kind and 2/15 different-kind cases | `src/rsets/agent_rag.py` `_shape`, `make_fault`; `results/tables/stage_d_enum_qwen2.5_7b__fresh.jsonl` |
| B3 | High | The scorer was built and checked on MultiHop-RAG names, then reused on MuSiQue without validation. It accepts "2018" for "February 7, 2018", and rejects a full sentence containing the right answer. 2 of the 3 hop-1, one-copy "failures" in Stage F and at least 4 of 17 hop-1/2 failures in Stage C contain the gold answer. The k=3 failure counts (37/40 and 9/30) are not affected by the second error | `src/rsets/scoring.py` `match`, `entity_correct`; used by `src/rsets/c1.py` `correct` |
| B4 | High | Questions share facts but were treated as independent: 40 questions with 28 distinct final facts (hop 3), 30 with 25 (hop 1), 41 with 27 (Stage C). Intervals are too narrow | `results/tables/stage_d_enum_*.jsonl`, `stage_c_cases_*.jsonl`; `src/rsets/stage_e.py` `boot_ci` |
| B5 | Medium | `probe_regen` = 1.00 is true by construction: restoring the only fault gives the clean run | `scripts/stage_c.py` `case` |
| B6 | Medium | The agent used all 4 searches in 123/123 Stage C runs. It behaves as a fixed 8-paragraph reader and never sees its earlier queries | `src/rsets/agent_rag.py` `run_agent`; `results/tables/stage_c_cases_*.jsonl` |
| B7 | Medium | Only about 30% of questions pass the clean run, so results describe an easy subset | funnels in `reports/STAGE_C_*.md`, `reports/STAGE_D_*.md` |
| B8 | Medium | Restoring a copy also changes what is retrieved: read sets differ across states in 28/40 hop-3 questions | `results/tables/stage_d_enum_qwen2.5_7b__fresh.jsonl` |
| B9 | Low | Stage F runs print Stage D's pass/fail label, which does not apply to them | `scripts/stage_d.py`, `src/rsets/redundancy.py` `summarize` |
| B10 | Low | Stage D saves no search steps, so its trajectories cannot be inspected later | `src/rsets/redundancy.py` `enumerate_redundant` |

**Correction to my own earlier audit.** `docs/CODE_AUDIT.md` section C lists scoring as checked and correct. B3 shows that is wrong for MuSiQue.

## 3. Data leakage
| ID | Finding | Evidence | Effect |
|---|---|---|---|
| L1 | Clean answers survive the fault (B1). Of 65 absorbed hop-1/2 faults, 17 were never read, 42 had the clean answer in another paragraph the agent read, 6 neither | `reports/LEAKAGE_AUDIT.md` | "Recovery" is mostly not shown to be recovery |
| L2 | The specialist prompt was chosen on queries [0,60) and checked on [300,400) of the 816 queries later used to build the benchmark. The builder has no exclusion for them. Overlap not counted | `docs/DECISIONS.md` D12; `scripts/p0_build_bundles.py` | Phase 0-2 accuracy may be optimistic |
| L3 | Benchmark rules and one gate were changed after seeing results. Both are disclosed | `docs/DECISIONS.md` D13; `DECISION_LOG.md` D24 | Those runs are exploratory, not confirmatory |
| L4 | Judges and probes receive the gold answer | `src/rsets/diagnosers.py` | Acceptable if stated; not a deployable setting |

No hard-coded results were found, and no metric was changed to turn a fail into a pass.

## 4. Results that can be trusted
| Result | Why | Limit |
|---|---|---|
| Warm Ollama is not repeatable (identical in all 5 passes: 0.825); unloading per request is (0.995) | 200 prompts, repeated passes: `reports/REPLAY_CERTIFICATE*.json` | One machine, one model, already known in the literature |
| Leakage rates by hop: 94 / 91 / 6% | Computed over all 759 eligible questions, no model | "Named elsewhere" does not prove the agent used it |
| Simple level-by-level search is exact and cheaper than our cluster method (16.1 vs 20.2 calls) | Exhaustive tables: `reports/PHASE2_SEARCH_qwen2.5_7b_stress.md` | Exactness is guaranteed by design; only the cost is a finding |
| At hop 3, trying one copy at a time finds the exact answer in 92% of failures and leaves little room for a new method | `reports/STAGE_E1_qwen2.5_7b__fresh.md` | n = 37, affected by B2 and B4 |
| Stage G failed its pre-set rule: +10 points [-3, 27] against a required +20 | Pasted report, typed swaps, no shared paragraphs | Pilot, n = 15 |
| Published scores of arXiv 2606.21553 re-computed for all 10 systems | Hash-checked released answers, separate scorer: `scripts/reproduce_ablation_paper.py` | **Re-scoring only.** Our model has generated nothing yet |

## 5. Results that cannot be relied on
| Result | Why | Evidence |
|---|---|---|
| "Early hops are robust, hop 3 is fragile" (Stage C, Stage F) | B1, B3, B4 | `reports/STAGE_C_*.md`, `reports/STAGE_D_*_h1_c3.md` |
| Hop-3 dose-response 5 / 16 / 37 of 40 | Direction is plausible; size is not usable because of B2 and B4 | `reports/STAGE_D_qwen2.5_7b__fresh.md` |
| "Any clean copy the agent reads repairs the answer" | Mixes wrong facts with nonsense swaps (B2) | `reports/STAGE_E_TAU_*.md` |
| Diagnoser accuracy at hops 1-2 | 8 and 9 failures, some mis-scored (B3) | `reports/STAGE_C_*.md` |
| Phase 0-2 tables | Warm-server labels; 66 queries but only 22 distinct answers ("Google" 16 times); answer-bearing facts removed in 60 of 66; exact family stable in only 14 of 24 reruns of the hardest cases | `results/tables/p0_enum_*`, `p2_noise_audit_*`, `data/processed/bundles_*_stress.jsonl` |
| C1 v1 and v2 | v1 NO-GO, v2 NOT-OK (18 usable questions) | `reports/C1_GATE_*.md`, `reports/C1V2_PROBE_*.md` |
| Hop-2 "no failures" | 7 questions | `reports/STAGE_D_*_h2_c3.md` |

Warm and fresh runs agree on correctness in 110 of 114 matching cells, so the warm-server problem alone did not cause the wrong conclusions.

## 6. Repeated failures
| Direction | Outcome | Log |
|---|---|---|
| Cluster search for repair sets | Lost to level-by-level search | D16 |
| "Restoring more hurts" mechanism | Random-looking flips, 2-3% per step | D19 |
| Aggregation rule | Missed its bar | D20 |
| Multi-hop faults on MultiHop-RAG | Data has no hop chains | D22 |
| C1 v1, then notes agent v2 | NO-GO, NOT-OK | D24, D28 |
| Redundancy as the cause of absorption | Confounded with hop | D25 |
| Guided probing (Stage E) | METHOD-FAIL | D38 |
| Copies at hops 1-2 (Stage F) | Stopped at hop 2; underpowered at hop 1 | D40, D42 |
| Branch-complete faults (Stage G) | PILOT-STOP | D44 |
| Hop necessity (Stage H) | On hold; the test is already published (REALHOP, 2609.36984) | D45 |

## 7. Patterns across runs
- **P1 Warnings were logged, then built over.** D25 and D27 (23 Dec) already suspected the agent was bypassing corrupted paragraphs. Stages C, D and F were then built on the same faults. This cost the most time.
- **P2 Novelty was checked after building**, so several ideas were found published or partly covered late.
- **P3 Weak comparisons made gates pass.** Stage D's bar left out the one-copy-at-a-time baseline, which later scored 92%.
- **P4 Small samples.** Key cells had 7 to 17 failures, and one test (H3) could not be evaluated.
- **P5 One model, one seed.** Every experiment used qwen2.5:7b with seed 0. No result has a spread across seeds.
- **P6 Components were reused outside where they were validated** (scorer, swap rule).
- **P7 The agent leans on shortcuts.** Faults at hops 1-2 rarely matter, even with a complete false chain (wrong answer adopted in 1 of 30 runs).
- **P8 Documents drifted.** `README.md` and `MASTER_CONTEXT.md` still describe the first project. `STATE.md` now replaces them as the entry point.

## 8. Reusable code
| Keep | Path | Note |
|---|---|---|
| Cached, repeatable model calls | `src/rsets/llm.py` | Best asset. Refuses to mix model builds |
| Repeatability test | `scripts/replay_certificate.py` | Reuse for any new model |
| Repair-set enumeration and search | `src/rsets/repair_sets.py`, `search.py`, `baselines.py`, `stage_e.py` | Tested; independent of the dataset |
| Intervals and paired tests | `src/rsets/stats.py`, `p1_metrics.py` | Resample by shared fact, not by question |
| Shared-paragraph grouping | `src/rsets/necessity.py` `clusters` | Fixes B4 |
| Type-safe swaps | `src/rsets/branch.py` `typed_swap` | Replaces `_shape`; keeps few questions |
| Two-way paraphrase check | `src/rsets/nli.py` | Fine as is |
| Published-results re-scoring | `scripts/reproduce_ablation_paper.py` | Model run still pending |
| Replace before reuse | `src/rsets/scoring.py` on MuSiQue; `make_fault` in `agent_rag.py` | B2, B3 |

## 9. Unused assets already on your disk
From `manifests/resources_manifest.json`, downloaded 11 December:
- `data/raw/agenticrag_fp/`: the AgenticRAG-FP authors' released results and trace cases.
- `refs/Research-AgenticRAG/`: their code. **No licence file, so read it but do not copy it.**
- `refs/EDGE/`: code for EDGE (2609.01360), with a licence file.
- `data/raw/hotpotqa_distractor_validation.jsonl`: 7,405 questions.

These should be the first candidates checked in Phase 2.

## 10. Conditions for any future experiment
1. Validate the scorer on the dataset in use before the first run.
2. Measure leakage without a model before spending GPU time.
3. Include the strongest simple baseline from the start.
4. Resample by shared fact; use at least 3 seeds.
5. Check for prior work before writing code.
6. A logged confound blocks the next stage until it is tested.
