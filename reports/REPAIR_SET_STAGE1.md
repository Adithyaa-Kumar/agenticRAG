# Repair sets, stage 1: kill test on two-chain questions

234 bridge-comparison questions of 2WikiMultiHopQA, qwen2.5:7b, hybrid search start, same reader prompt. Exploration set.

| evidence | questions | all gold evidence | EM | F1 | EM change against one change |
|---|---|---|---|---|---|
| hybrid search | 234 | 1.3 | 20.1 | 20.5 | +1.3 [-2.6, 5.1] |
| PairRepair, one change | 234 | 9.4 | 18.8 | 19.0 | - |
| REPAIR SET | 234 | 73.9 | 16.7 | 16.8 | -2.1 [-6.0, 1.7] |
| ceiling: missing gold inserted | 112 | 100.0 | 24.1 | 24.5 | +2.7 [-4.5, 9.8] |

**STAGE 1: KILLED**   repair set minus one change: EM -2.1 [-6.0, 1.7] (needs at least +5 and the interval above 0)
   repair set minus original: EM -3.4 [-7.3, 0.4]

   evidence completed by the set: 151 questions, EM 18.5 -> 16.6
   already complete: 22 questions, EM 18.2 -> 18.2
   still incomplete: 61 questions, EM 19.7 -> 16.4

passages changed by the set: 0 in 8, 1 in 90, 2 in 133, 3 in 3 questions; prompts that did not fit: 0; unfinished answers: 0
