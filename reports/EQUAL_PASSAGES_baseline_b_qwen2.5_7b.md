# Second agent study, same number of passages (qwen2.5:7b, two fixed searches (their best system))

1000 questions. Our search finds 97.2% of their saved top 5 (needs 90%): ok

## Complete evidence, percent of questions

| their system | model calls | passages | complete | plain RAG, same number | system minus plain | plain + PairRepair | against plain | against the system | system + PairRepair |
|---|---|---|---|---|---|---|---|---|---|
| plain RAG, 5 passages | 1.0 | 5.0 | 29.4 | 29.4 |  | 61.4 | +32.0 [29.0, 34.9] | +32.0 [29.0, 34.9] | 61.4 |
| two fixed searches (their best system) | 2.0 | 8.5 | 57.3 | 37.2 | +20.1 [17.2, 23.0] | 68.3 | +31.1 [28.3, 34.0] | +11.0 [7.8, 14.2] | 75.5 |
| agent without decomposition | 4.1 | 7.5 | 50.8 | 34.8 | +16.0 [13.6, 18.4] | 66.3 | +31.5 [28.6, 34.4] | +15.5 [12.4, 18.6] | 70.8 |
| full agent | 5.1 | 9.7 | 45.6 | 37.1 | +8.5 [5.8, 11.2] | 68.2 | +31.1 [28.3, 34.0] | +22.6 [19.3, 25.9] | 70.7 |

Plain RAG makes 1 model call and PairRepair adds none.

## Answers, 1000 questions

| evidence | EM | F1 | EM against 5 passages |
|---|---|---|---|
| plain RAG, 5 passages | 30.3 | 39.3 |  |
| two fixed searches (their best system) | 39.2 | 49.8 | +8.9 [6.8, 11.0] |
| plain RAG, as many passages | 32.6 | 42.0 | +2.3 [0.8, 3.8] |
| plain RAG, as many passages + PairRepair | 43.4 | 55.0 | +13.1 [10.8, 15.4] |
| two fixed searches (their best system) + PairRepair | 45.2 | 56.3 | +14.9 [12.4, 17.4] |

gain as published, their model: +8.3 [6.1, 10.6]; the same comparison with our reader: +8.9 [6.8, 11.0]

**V1. TWO FIXED SEARCHES (THEIR BEST SYSTEM) AGAINST PLAIN RAG WITH AS MANY PASSAGES: REAL GAIN**   EM +6.6 [4.4, 8.8]
**V2. PAIRREPAIR ON PLAIN RAG: PASS**   EM +10.8 [8.7, 13.0] (needs at least +2.0, interval above 0)
**V3. PLAIN RAG + PAIRREPAIR AGAINST TWO FIXED SEARCHES (THEIR BEST SYSTEM): BETTER**   EM +4.2 [1.9, 6.5]
PairRepair on their system: +6.0 [4.4, 7.6]
their system + PairRepair against plain RAG + PairRepair (added after the first run, no verdict): +1.8 [-0.1, 3.7]

Rules: reports/EQUAL_PASSAGES_RULES.md
