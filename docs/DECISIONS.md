# Decisions and findings

Status: **fixed** = measured or verified; **default** = my proposal, used until you overrule it; **open** = needs your decision.

## Decisions
| ID | Decision | Status |
|---|---|---|
| D1 | Backend: Ollama, greedy decoding (temperature 0, top_k 1, seed 0, num_ctx 4096), every call memoized by `CachedLLM`; the cache file is a publishable artifact | fixed |
| D2 | Study model: chosen by the rule in `configs/gates/model_selection.yaml` after `compare_models.py` (candidates: qwen2.5:7b, llama3.1:8b) | open until compared |
| D3 | Primary analysis on the 816 inference queries (entity answers); Yes/No types secondary with chance correction; 301 null queries excluded | default |
| D4 | Evidence unit = one MultiHop-RAG `fact` sentence; 3 specialists, 2 seeded distractors each, arbiter sees findings only | default (`configs/pipeline.yaml`) |
| D5 | Dependence tiers D0 / D1 / D2 = faulty claim carried by 1 / 2 / 3 units (paraphrased copies, NLI-validated) | default |
| D6 | Fault injection: swap the gold entity in an answer-bearing fact for a same-type entity; keep a bundle only if the pipeline answer actually flips | default |
| D7 | Scorer v3 (src/rsets/scoring.py): v2 plus single-token-only prefix match and company-form words non-identifying; agrees with all 57 reviewed ledger pairs | fixed |
| D9 | Pipeline v2: distractors exclude gold answer, initialism, swapped entities, same-article and near-duplicate facts; strict ONLY-evidence prompts; finding_max_tokens 80 | fixed |
| D12 | Pipeline v4: specialist prompt `always_ent` (no NONE option; reports main entity + snippet content; arbiter filters relevance). Chosen by `p0_prompt_probe.py` under a pre-declared rule (dev acc >= 0.85): dev[0,60) 0.900, hold-out[300,400) 0.890; rejected: v3_current 0.583, extract 0.417, entity 0.733, judge 0.567, always 0.833. Round-2 rule relaxation (no dist_NONE gate for no-NONE variants) made after round 1 failed; foundation check specialist_relevance replaced by specialist_engagement | fixed |
| D13 | Benchmark construction after pilot #1 (decision FIX): `exactly_one` kept only 15/816 queries (451 of 482 eligible had several answer-bearing facts) and those were hard (D0 base-fail 9/15). Now `single_support` (one seeded answer-bearing fact + bridge facts; the other answer-bearing facts are dropped from that query's evidence) plus `prescreen_clean` (fault-free pipeline run must be correct; rejects are counted in the funnel). base_fail_max (0.35) is now measured AFTER the pre-screen, i.e. it detects copy-induced instability only. Both changes were made after seeing pilot #1 and must be disclosed; pilot #1 results are kept in the log | fixed |
| D11 | Pipeline v3: v2 pipeline accuracy 0.7633 (v1 0.9033 was leak-inflated); diagnosis: 58/71 failures are specialist loss, 364/859 gold-holding specialists said NONE; v3 specialist prompt reports partial, entity-naming findings (arbiter prompt unchanged) | fixed |
| D10 | Phase 0 gates pre-registered in `configs/gates/phase0.yaml`; commit before the pilot run | fixed |
| D8 | Fine-tuning is optional and comes after the benchmark and baselines exist (3B QLoRA is the only size that plausibly fits 6 GB) | default |

## Findings so far
- **F1 Natural redundancy is negligible.** TF-IDF near-duplicates: 1 pair of 609 articles at >= 0.8; 17 articles (4.1% of queries) at >= 0.6; 121 articles (39% of queries) at >= 0.4, which is topical overlap, not shared claims. Dependence must be constructed.
- **F2 Gold answers are concentrated.** Inference: "Sam Bankman-Fried" 275/816 (33.7%) and "Google" 212 (26.0%). Comparison 95.9% Yes/No (Yes 512, No 309); temporal 89.5% Yes/No (Yes 270, No 252).
- **F3 Scorer v1 was wrong, systematically.** A blind audit (80 rows, labels by Claude, see below) found false negatives in 18/40 rows the scorer called wrong. Across all 816 rows, 44 of the 49 evidence-mode "errors" were correct answers ("SBF", "Fed", an abbreviation of a long name, a gold with a parenthetical). Scorer v2 flips 48 judgements, each reviewed. Corrected numbers for qwen2.5:7b: with evidence 0.9939 (reported earlier as 0.94), closed-book 0.4093, evidence-dependent pool 479 (was 454).
- **F4 Pipeline** (measured with scorer v1, to be recomputed): 0.92 vs 0.933 single-pass on 150 queries; distractor-only specialists answer NONE 95% of the time; specialists holding a gold fact answer NONE 28% of the time, so many gold facts are not answer-bearing on their own.
- **F5 Run-to-run variation exists and is not caused by CPU offload.** 20 queries x 3 uncached repeats: finding agreement 0.933 for both the 3B (100% GPU) and the 7B (84% GPU); final-answer agreement 0.95 (3B) and 1.00 (7B). Cause unresolved. Handling: memoization, publish the cache, report label stability.

## Labeling disclosure
The 80-row blind audit (`results/tables/audit_dev_v1_*`) and the pair-level review ledger were labeled by Claude (an LLM), not by a human, under a fixed policy written before the automatic labels were opened: 1 = same real-world entity (exact, surname, short name, initialism, plural, qualifier difference); 0 = different entity, empty, or hedged. Three pairs are marked ambiguous and counted separately. A human spot-check of the ledger's `?` rows and a random 20 pairs is a cheap upgrade whenever convenient.
