# REPRODUCTION: arXiv 2606.21553

## Level 1: published table recomputed from the released answers (5,000 questions, independent scorer)

| system | EM paper | EM ours | F1 paper | F1 ours | match |
|---|---|---|---|---|---|
| baseline | 43.1 | 43.1 | 54.0 | 54.0 | yes |
| full | 53.2 | 53.2 | 61.6 | 61.6 | yes |
| hybrid | 55.0 | 55.0 | 63.5 | 63.5 | yes |
| dense | 53.0 | 53.0 | 61.9 | 61.9 | yes |
| sparse | 53.0 | 53.0 | 61.2 | 61.2 | yes |
| no_decomp | 51.9 | 51.9 | 60.1 | 60.1 | yes |
| no_reranker | 51.5 | 51.5 | 59.4 | 59.4 | yes |
| steps_1 | 46.1 | 46.1 | 53.9 | 53.9 | yes |
| steps_2 | 52.9 | 52.9 | 61.3 | 61.3 | yes |
| steps_3 | 53.2 | 53.2 | 61.6 | 61.6 | yes |

## Level 2: evidence x prompt swap (qwen2.5:7b, 3 samples x 5 questions, held-out half only)

| evidence | prompt | EM | F1 | contains | EM per sample | EM in the paper, same questions |
|---|---|---|---|---|---|---|
| plain | plain | 40.0 | 47.0 | 66.7 | 0.0 / 60.0 / 60.0 | 40.0 |
| plain | agent | 53.3 | 62.2 | 66.7 | 20.0 / 60.0 / 80.0 | never tested |
| agent | plain | 26.7 | 34.5 | 66.7 | 0.0 / 40.0 / 40.0 | never tested |
| agent | agent | 66.7 | 75.6 | 80.0 | 20.0 / 80.0 / 100.0 | 60.0 |

**1. REPRODUCTION: TRIAL SIZE, NOT A RESULT: MISS**   EM minus paper: plain +0.0, agent +6.7 (tolerance 3); agent minus plain +26.7 [6.7, 46.7]
   same answer as the paper: plain 67%, agent 87%; prompts that look cut short: 0; answers stopped by the length limit: 0

| effect on | published-style gap | same prompt: evidence only | same evidence: prompt only |
|---|---|---|---|
| EM | +26.7 [6.7, 46.7] | +13.3 [0.0, 33.3] | +13.3 [-13.3, 40.0] |
| F1 | +28.6 [6.7, 52.6] | +13.3 [0.0, 33.3] | +15.2 [-11.0, 40.7] |
| contains | +13.3 [-13.3, 40.0] | +13.3 [0.0, 33.3] | +0.0 [-26.7, 26.7] |

**2. IS THE GAIN MOSTLY THE PROMPT? TRIAL SIZE, NOT A RESULT: NOT EVALUATED (reproduction missed)**   evidence explains 50% of the EM gap; evidence effect minus half the gap +0.0 [-16.7, 20.0]

**3. PLAIN-FIRST METHOD: TRIAL SIZE, NOT A RESULT: NOT EVALUATED (reproduction missed)**   EM 66.7, F1 75.6, contains 80.0, agent needed for 53%
   against the agent +0.0 [0.0, 0.0]; against plain evidence with the agent prompt +13.3 [0.0, 33.3] (both intervals must be above 0)

control, agent prompt without relevance scores, first sample: EM +0.0 [0.0, 0.0] against the prompt with scores

seconds per answer on this machine (answering only): plain evidence + plain prompt 8.9, plain evidence + agent prompt 4.2, agent evidence + plain prompt 2.8, agent evidence + agent prompt 4.9

Scope: answer generation only; the paper's passages are reused. One model, one dataset.
