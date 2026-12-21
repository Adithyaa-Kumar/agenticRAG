# Phase 0 report (qwen2.5:7b, scale pilot)

## Decision: **GO**

- set-valued ambiguity appears under dependence and defeats the single-fault baseline

## Per tier

| tier | bundles | base-fail | valid | failed | absorbed | yield | ambiguity | LOO success | regimes |
|---|---|---|---|---|---|---|---|---|---|
| D0 | 66 | 0 | 66 | 63 | 3 | 0.9545 [0.8747, 0.9844] | 0.0 [0.0, 0.0575] | 1.0 | {'unique_singleton': 63} |
| D1 | 66 | 7 | 59 | 55 | 4 | 0.9322 [0.8382, 0.9733] | 0.6182 [0.4861, 0.7348] | 0.3818 | {'unique_joint': 7, 'multiple': 27, 'unique_singleton': 21} |
| D2 | 66 | 0 | 66 | 64 | 2 | 0.9697 [0.8961, 0.9917] | 0.9531 [0.871, 0.9839] | 0.2031 | {'unique_joint': 7, 'multiple': 54, 'unique_singleton': 3} |

## Gate checks

| check | value | need | ok |
|---|---|---|---|
| base_fail_rate | 0.0354 | <= 0.35 | True |
| paraphrase_valid_rate | 0.9539 | >= 0.7 | True |
| monotone_violation_rate | 0.0275 | <= 0.15 | True |
| label_stability | 0.85 | >= 0.85 | True |
| injection_yield_D0 | 0.9545 | >= 0.3 | True |
| failed_in_D0 | 63 | >= 20 | True |
| failed_in_D1 | 55 | >= 20 | True |
| failed_in_D2 | 64 | >= 20 | True |
| ambiguity_D2 | 0.9531 | >= 0.15 | True |
| ambiguity_gap_D2_minus_D0 | 0.9531 | >= 0.1 | True |
| single_fault_baseline_drop | 0.7969 | >= 0.15 | True |

## Validity

- paraphrase validity: 0.9539  (pairs 352/369)
- label stability (uncached rerun): 0.85 on 20 bundles
- monotonicity violations among failed bundles: 0.0275
- base-fail rate: 0.0354
- leak violations: 0

## Build funnel

- inference_queries: 816
- closed_book_wrong: 482
- clean_pipeline_wrong: 106
- gold_type_unknown: 239
- conjunctive_gold: 5
- tier_build_failed:invalid_copy:nli: 12
- tier_build_failed:invalid_copy:entity_check: 5
- tier_build_failed:invalid_copy:duplicate_copies: 1
- gold_cap_reached: 47
- no_answer_bearing_fact: 1
- queries_kept: 66

## Environment

- model: qwen2.5:7b
- scale: pilot
- digest: 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e
- ollama_version: 0.40.25
- git_commit: 5fb4648
- pipeline_version: 4
- scorer_version: 3
- foundation_gate: PASS
- config_hashes: {'bench.yaml': '7f6aeecacb3c', 'pipeline.yaml': '1ffe5f46d0bb', 'scoring.yaml': 'fd09fd68f029', 'gates/phase0.yaml': 'f4027795b4e3'}
- bundles: 198
- queries: 66
- tagger: 3.8.21/en_core_web_sm
- nli: C:\agenticRAG\rag\models\hf\nli-deberta-v3-base
