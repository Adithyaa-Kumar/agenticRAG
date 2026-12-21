# Phase 0 report (qwen2.5:7b, scale pilot)

## Decision: **FIX**

- too many bundles fail even when fully restored (clean-bundle accuracy too low)

## Per tier

| tier | bundles | base-fail | valid | failed | absorbed | yield | ambiguity | LOO success | regimes |
|---|---|---|---|---|---|---|---|---|---|
| D0 | 15 | 9 | 6 | 5 | 1 | 0.8333 [0.4365, 0.9699] | 0.0 [0.0, 0.4345] | 1.0 | {'unique_singleton': 5} |
| D1 | 15 | 7 | 8 | 7 | 1 | 0.875 [0.5291, 0.9776] | 0.4286 [0.1582, 0.7495] | 0.5714 | {'multiple': 2, 'unique_singleton': 4, 'unique_joint': 1} |
| D2 | 15 | 2 | 13 | 12 | 1 | 0.9231 [0.6669, 0.9863] | 1.0 [0.7575, 1.0] | 0.3333 | {'multiple': 10, 'unique_joint': 2} |

## Gate checks

| check | value | need | ok |
|---|---|---|---|
| base_fail_rate | 0.4 | <= 0.35 | False |
| paraphrase_valid_rate | 1.0 | >= 0.7 | True |
| monotone_violation_rate | 0.0417 | <= 0.15 | True |
| label_stability | 0.95 | >= 0.85 | True |
| injection_yield_D0 | 0.8333 | >= 0.3 | True |

## Validity

- paraphrase validity: 1.0  (pairs 30/30)
- label stability (uncached rerun): 0.95 on 20 bundles
- monotonicity violations among failed bundles: 0.0417
- base-fail rate: 0.4
- leak violations: 0

## Build funnel

- inference_queries: 816
- closed_book_wrong: 482
- multiple_answer_bearing_facts: 451
- conjunctive_gold: 5
- gold_type_unknown: 10
- no_answer_bearing_fact: 1
- queries_kept: 15

## Environment

- model: qwen2.5:7b
- scale: pilot
- digest: 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e
- ollama_version: 0.40.25
- git_commit: 6869f90
- pipeline_version: 4
- scorer_version: 3
- foundation_gate: PASS
- config_hashes: {'bench.yaml': '345536eda31c', 'pipeline.yaml': '1ffe5f46d0bb', 'scoring.yaml': 'fd09fd68f029', 'gates/phase0.yaml': 'f4027795b4e3'}
- bundles: 45
- queries: 15
- tagger: 3.8.21/en_core_web_sm
- nli: C:\agenticRAG\rag\models\hf\nli-deberta-v3-base
