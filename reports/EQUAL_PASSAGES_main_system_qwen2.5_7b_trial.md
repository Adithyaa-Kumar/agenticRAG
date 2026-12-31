# Second agent study, same number of passages (qwen2.5:7b, full agent)

5 questions. Our search finds 100.0% of their saved top 5 (needs 90%): ok

## Complete evidence, percent of questions

| their system | model calls | passages | complete | plain RAG, same number | system minus plain | plain + PairRepair | against plain | against the system | system + PairRepair |
|---|---|---|---|---|---|---|---|---|---|
| plain RAG, 5 passages | 1.0 | 5.0 | 40.0 | 40.0 |  | 80.0 | +40.0 [0.0, 80.0] | +40.0 [0.0, 80.0] | 80.0 |
| two fixed searches (their best system) | 2.0 | 8.2 | 60.0 | 60.0 | +0.0 [-60.0, 60.0] | 100.0 | +40.0 [0.0, 80.0] | +40.0 [0.0, 80.0] | 100.0 |
| agent without decomposition | 3.8 | 6.8 | 60.0 | 60.0 | +0.0 [0.0, 0.0] | 100.0 | +40.0 [0.0, 80.0] | +40.0 [0.0, 80.0] | 100.0 |
| full agent | 4.4 | 9.0 | 60.0 | 60.0 | +0.0 [0.0, 0.0] | 100.0 | +40.0 [0.0, 80.0] | +40.0 [0.0, 80.0] | 100.0 |

Plain RAG makes 1 model call and PairRepair adds none.

## Answers, 5 questions

| evidence | EM | F1 | EM against 5 passages |
|---|---|---|---|
| plain RAG, 5 passages | 40.0 | 40.0 |  |
| full agent | 80.0 | 80.0 | +40.0 [0.0, 80.0] |
| plain RAG, as many passages | 60.0 | 60.0 | +20.0 [0.0, 60.0] |
| plain RAG, as many passages + PairRepair | 60.0 | 70.0 | +20.0 [0.0, 60.0] |
| full agent + PairRepair | 80.0 | 90.0 | +40.0 [0.0, 80.0] |

gain as published, their model: +20.0 [0.0, 60.0]; the same comparison with our reader: +40.0 [0.0, 80.0]

**V1. FULL AGENT AGAINST PLAIN RAG WITH AS MANY PASSAGES: TRIAL SIZE, NOT A RESULT: NOT VALID (no gain to explain)**   EM +20.0 [0.0, 60.0]
**V2. PAIRREPAIR ON PLAIN RAG: TRIAL SIZE, NOT A RESULT: FAIL**   EM +0.0 [0.0, 0.0] (needs at least +2.0, interval above 0)
**V3. PLAIN RAG + PAIRREPAIR AGAINST FULL AGENT: TRIAL SIZE, NOT A RESULT: NO DIFFERENCE SHOWN**   EM -20.0 [-60.0, 0.0]
PairRepair on their system: +0.0 [0.0, 0.0]

Rules: reports/EQUAL_PASSAGES_RULES.md
