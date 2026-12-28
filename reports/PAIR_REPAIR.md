# PairRepair on the systems of arXiv 2606.21553

## Answers after evidence repair (qwen2.5:7b, 3 samples x 500 held-out questions, same agent prompt everywhere)

| system | evidence | all gold evidence | EM | F1 | contains | EM change | wrong to right | right to wrong | questions changed |
|---|---|---|---|---|---|---|---|---|---|
| plain RAG | original | 75.1 | 57.5 | 65.4 | 62.3 | - | - | - | - |
| plain RAG | PairRepair (MAIN) | 89.7 | 62.1 | 70.5 | 67.3 | +4.6 [3.4, 5.9] | 5.4% | 0.8% | 44% |
| plain RAG | ablation: no gap check | 89.2 | 61.9 | 70.1 | 66.9 | +4.4 [2.9, 5.8] | 6.3% | 1.9% | 100% |
| plain RAG | trained ranker + gate | 90.3 | 62.5 | 70.8 | 67.5 | +5.0 [3.9, 6.2] | 5.4% | 0.4% | 21% |
| best agent | original | 69.1 | 56.8 | 64.2 | 60.8 | - | - | - | - |
| best agent | PairRepair (MAIN) | 86.0 | 62.3 | 70.4 | 67.1 | +5.5 [4.3, 6.8] | 6.1% | 0.5% | 44% |
| best agent | ablation: no gap check | 86.9 | 63.1 | 71.1 | 67.7 | +6.3 [4.8, 7.8] | 7.7% | 1.5% | 100% |
| best agent | trained ranker + gate | 87.0 | 63.1 | 70.9 | 67.7 | +6.3 [5.0, 7.5] | 6.5% | 0.2% | 23% |

**1. PAIRREPAIR, MAIN VERSION: SURVIVES**   best agent +5.5 [4.3, 6.8] (needs the interval above 0 and at least +2.0), plain RAG +4.6 [3.4, 5.9] (needs more than 0)

**2. TRAINED RANKER: SURVIVES on the same bar with a stricter 97.5% interval**   best agent +6.3 [4.9, 7.7], plain RAG +5.0 [3.7, 6.4]
   ranker minus main version, both systems averaged: +0.6 [-0.1, 1.2]; not shown to be better than the main version

Added after the run, descriptive only: plain RAG with PairRepair minus the paper's best agent without it, same prompt: +5.3 [3.3, 7.4]

### Controls and ceiling (first sample, 500 questions)

The ablation and the two controls always change exactly one passage, so the last column compares like with like.

| system | evidence | all gold evidence | EM | EM change | no-gap-check version minus this |
|---|---|---|---|---|---|
| plain RAG | original | 73.2 | 58.4 | - | - |
| plain RAG | PairRepair (MAIN) | 87.8 | 63.2 | +4.8 [2.8, 7.0] | - |
| plain RAG | ablation: no gap check | 87.6 | 62.4 | +4.0 [1.4, 6.6] | - |
| plain RAG | control: next BM25 passage | 74.8 | 58.4 | +0.0 [-1.6, 1.6] | +4.0 [1.8, 6.4] |
| plain RAG | control: link scored alone | 78.2 | 58.8 | +0.4 [-1.8, 2.6] | +3.6 [1.4, 6.0] |
| plain RAG | ceiling: missing gold inserted | 99.0 | 67.6 | +9.2 [6.6, 12.0] | - |
| best agent | original | 68.0 | 58.4 | - | - |
| best agent | PairRepair (MAIN) | 83.4 | 62.6 | +4.2 [2.2, 6.4] | - |
| best agent | ablation: no gap check | 84.4 | 63.0 | +4.6 [2.2, 7.2] | - |
| best agent | control: next BM25 passage | 73.2 | 59.6 | +1.2 [-0.4, 3.0] | +3.4 [1.2, 5.8] |
| best agent | control: link scored alone | 78.0 | 61.4 | +3.0 [0.8, 5.4] | +1.6 [-0.6, 4.0] |
| best agent | ceiling: missing gold inserted | 99.8 | 68.8 | +10.4 [7.8, 13.2] | - |

**3. DOES SCORING PAIRS MATTER FOR THE EVIDENCE? YES**   no-gap-check version minus link scored alone, all gold evidence: best agent +6.4 [3.8, 9.2], plain RAG +9.4 [6.8, 12.2]

### Does better evidence become a better answer? (main version)

| system | what the change did | questions | EM before | EM after |
|---|---|---|---|---|
| plain RAG | completed the evidence | 222 | 24.8 | 55.9 |
| plain RAG | evidence was already complete | 1123 | 69.1 | 69.2 |
| plain RAG | still incomplete | 152 | 20.4 | 20.4 |
| plain RAG | lost a gold passage | 3 | 33.3 | 0.0 |
| best agent | completed the evidence | 253 | 29.6 | 64.0 |
| best agent | evidence was already complete | 1037 | 68.7 | 68.4 |
| best agent | still incomplete | 210 | 31.0 | 30.5 |

drift check, 400 Phase 3 prompts asked again: same answer 98%, EM +0.2 [0.0, 0.8]
changes skipped because the prompt would not fit: 0; prompts that look cut short: 0; answers stopped by the length limit: 0; answers aborted by the repeat limit, scored as wrong: 0

Scope: one model, one dataset, one paper's systems. The corpus is the paper's 46,319 passages, not all of Wikipedia. Gold labels are used only for scoring, for training the ranker on other questions, and in the ceiling row.
