# PLAIN-FIRST ESCALATION (released answers of arXiv 2606.21553, no model calls)

## explored half (2500 questions)

| system | EM | F1 | contains | agent runs | EM minus agent [95%] | contains minus agent [95%] |
|---|---|---|---|---|---|---|
| agent always | 55.0 | 63.4 | 61.1 | 100% | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] |
| plain RAG always | 43.6 | 54.2 | 66.2 | 0% | -11.4 [-13.4, -9.5] | +5.2 [3.4, 6.9] |
| **plain first, agent if > 5 words** | 58.1 | 67.0 | 64.3 | 36% | +3.1 [1.8, 4.4] | +3.2 [2.0, 4.4] |
| same, cut 3 | 58.6 | 66.7 | 63.6 | 43% | +3.6 [2.4, 4.8] | +2.6 [1.4, 3.7] |
| same, cut 8 | 56.7 | 66.4 | 64.9 | 33% | +1.7 [0.3, 3.2] | +3.8 [2.6, 5.1] |
| same, cut 12 | 53.9 | 64.2 | 65.3 | 27% | -1.1 [-2.6, 0.5] | +4.2 [2.8, 5.6] |
| control: same share, chosen at random | 47.4 | 57.6 | 64.3 | 36% | -7.6 [-9.2, -6.1] | +3.2 [1.8, 4.7] |

## held out half (2500 questions)

| system | EM | F1 | contains | agent runs | EM minus agent [95%] | contains minus agent [95%] |
|---|---|---|---|---|---|---|
| agent always | 55.0 | 63.5 | 61.2 | 100% | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] |
| plain RAG always | 42.7 | 53.8 | 66.2 | 0% | -12.3 [-14.3, -10.3] | +5.0 [3.4, 6.8] |
| **plain first, agent if > 5 words** | 58.0 | 66.9 | 64.2 | 38% | +2.9 [1.6, 4.3] | +3.1 [1.8, 4.3] |
| same, cut 3 | 58.3 | 66.6 | 63.7 | 44% | +3.3 [2.1, 4.5] | +2.6 [1.4, 3.7] |
| same, cut 8 | 56.4 | 66.2 | 64.8 | 34% | +1.4 [0.0, 2.9] | +3.7 [2.4, 4.9] |
| same, cut 12 | 54.1 | 64.4 | 65.6 | 28% | -1.0 [-2.4, 0.6] | +4.4 [3.1, 5.7] |
| control: same share, chosen at random | 47.4 | 57.4 | 64.6 | 38% | -7.6 [-9.2, -6.0] | +3.4 [2.0, 4.8] |

Threat: plain RAG and the agent use different answer prompts. Plain evidence with the agent's prompt has never been run; if that single call does as well, this rule is pointless.
