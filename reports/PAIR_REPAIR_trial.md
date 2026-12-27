# PairRepair on the systems of arXiv 2606.21553

## Answers after evidence repair (qwen2.5:7b, 3 samples x 5 held-out questions, same agent prompt everywhere)

| system | evidence | all gold evidence | EM | F1 | contains | EM change | wrong to right | right to wrong | questions changed |
|---|---|---|---|---|---|---|---|---|---|
| plain RAG | original | 80.0 | 46.7 | 60.1 | 60.0 | - | - | - | - |
| plain RAG | PairRepair (MAIN) | 86.7 | 46.7 | 60.1 | 60.0 | +0.0 [0.0, 0.0] | 0.0% | 0.0% | 33% |
| plain RAG | ablation: no gap check | 86.7 | 46.7 | 59.4 | 60.0 | +0.0 [0.0, 0.0] | 0.0% | 0.0% | 100% |
| plain RAG | trained ranker + gate | 80.0 | 46.7 | 60.1 | 60.0 | +0.0 [0.0, 0.0] | 0.0% | 0.0% | 0% |
| best agent | original | 80.0 | 46.7 | 62.8 | 60.0 | - | - | - | - |
| best agent | PairRepair (MAIN) | 86.7 | 46.7 | 66.1 | 66.7 | +0.0 [0.0, 0.0] | 0.0% | 0.0% | 33% |
| best agent | ablation: no gap check | 86.7 | 46.7 | 66.1 | 66.7 | +0.0 [0.0, 0.0] | 0.0% | 0.0% | 100% |
| best agent | trained ranker + gate | 86.7 | 53.3 | 66.8 | 66.7 | +6.7 [0.0, 20.0] | 6.7% | 0.0% | 7% |

**1. PAIRREPAIR, MAIN VERSION: TRIAL SIZE, NOT A RESULT: KILLED**   best agent +0.0 [0.0, 0.0] (needs the interval above 0 and at least +2.0), plain RAG +0.0 [0.0, 0.0] (needs more than 0)

**2. TRAINED RANKER: TRIAL SIZE, NOT A RESULT: KILLED on the same bar with a stricter 97.5% interval**   best agent +6.7 [0.0, 26.7], plain RAG +0.0 [0.0, 0.0]
   ranker minus main version, both systems averaged: +3.3 [0.0, 10.0]; not shown to be better than the main version

### Controls and ceiling (first sample, 5 questions)

The ablation and the two controls always change exactly one passage, so the last column compares like with like.

| system | evidence | all gold evidence | EM | EM change | no-gap-check version minus this |
|---|---|---|---|---|---|
| plain RAG | original | 100.0 | 20.0 | - | - |
| plain RAG | PairRepair (MAIN) | 100.0 | 20.0 | +0.0 [0.0, 0.0] | - |
| plain RAG | ablation: no gap check | 100.0 | 20.0 | +0.0 [0.0, 0.0] | - |
| plain RAG | control: next BM25 passage | 100.0 | 20.0 | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] |
| plain RAG | control: link scored alone | 100.0 | 20.0 | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] |
| plain RAG | ceiling: missing gold inserted | 100.0 | 20.0 | +0.0 [0.0, 0.0] | - |
| best agent | original | 100.0 | 20.0 | - | - |
| best agent | PairRepair (MAIN) | 100.0 | 20.0 | +0.0 [0.0, 0.0] | - |
| best agent | ablation: no gap check | 100.0 | 20.0 | +0.0 [0.0, 0.0] | - |
| best agent | control: next BM25 passage | 100.0 | 20.0 | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] |
| best agent | control: link scored alone | 100.0 | 20.0 | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] |
| best agent | ceiling: missing gold inserted | 100.0 | 20.0 | +0.0 [0.0, 0.0] | - |

**3. DOES SCORING PAIRS MATTER FOR THE EVIDENCE? TRIAL SIZE, NOT A RESULT: NOT SHOWN**   no-gap-check version minus link scored alone, all gold evidence: best agent +0.0 [0.0, 0.0], plain RAG +0.0 [0.0, 0.0]

### Does better evidence become a better answer? (main version)

| system | what the change did | questions | EM before | EM after |
|---|---|---|---|---|
| plain RAG | completed the evidence | 1 | 0.0 | 0.0 |
| plain RAG | evidence was already complete | 12 | 58.3 | 58.3 |
| plain RAG | still incomplete | 2 | 0.0 | 0.0 |
| best agent | completed the evidence | 1 | 0.0 | 0.0 |
| best agent | evidence was already complete | 12 | 58.3 | 58.3 |
| best agent | still incomplete | 2 | 0.0 | 0.0 |

drift check, 10 Phase 3 prompts asked again: same answer 100%, EM +0.0 [0.0, 0.0]
changes skipped because the prompt would not fit: 0; prompts that look cut short: 0; answers stopped by the length limit: 0

Scope: one model, one dataset, one paper's systems. The corpus is the paper's 46,319 passages, not all of Wikipedia. Gold labels are used only for scoring, for training the ranker on other questions, and in the ceiling row.
