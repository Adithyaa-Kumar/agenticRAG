# Second agent study, same number of passages (evidence only)

1000 questions. Our search finds 97.2% of their saved top 5 (needs 90%): ok

## Complete evidence, percent of questions

| their system | model calls | passages | complete | plain RAG, same number | system minus plain | plain + PairRepair | against plain | against the system | system + PairRepair |
|---|---|---|---|---|---|---|---|---|---|
| plain RAG, 5 passages | 1.0 | 5.0 | 29.4 | 29.4 |  | 61.4 | +32.0 [29.0, 34.9] | +32.0 [29.0, 34.9] | 61.4 |
| two fixed searches (their best system) | 2.0 | 8.5 | 57.3 | 37.2 | +20.1 [17.2, 23.0] | 68.3 | +31.1 [28.3, 34.0] | +11.0 [7.8, 14.2] | 75.5 |
| agent without decomposition | 4.1 | 7.5 | 50.8 | 34.8 | +16.0 [13.6, 18.4] | 66.3 | +31.5 [28.6, 34.4] | +15.5 [12.4, 18.6] | 70.8 |
| full agent | 5.1 | 9.7 | 45.6 | 37.1 | +8.5 [5.8, 11.2] | 68.2 | +31.1 [28.3, 34.0] | +22.6 [19.3, 25.9] | 70.7 |

Plain RAG makes 1 model call and PairRepair adds none.

Rules: reports/EQUAL_PASSAGES_RULES.md
