# Title Anchors, PairRepair and the agents of the second study (evidence only)

1000 questions, 91350 passages of 100 words, every arm in a row with the same number of passages.

## Complete evidence, percent of questions

| passages as in | plain RAG | + PairRepair | their system | + PairRepair | Title Anchors | + PairRepair | Title Anchors minus their system | plain + PairRepair minus Title Anchors | PairRepair on Title Anchors |
|---|---|---|---|---|---|---|---|---|---|
| full agent | 37.1 | 68.2 | 45.6 | 70.7 | 63.3 | 76.0 | +17.7 [13.9, 21.4] | +4.9 [1.6, 8.2] | +12.7 [10.5, 14.9] |
| two fixed searches (their best system) | 37.2 | 68.3 | 57.3 | 75.5 | 64.4 | 78.0 | +7.1 [3.5, 10.7] | +3.9 [0.4, 7.3] | +13.6 [11.5, 15.8] |
| plain RAG, 5 passages | 29.4 | 61.4 | 29.4 | 61.4 | 54.7 | 70.5 | +25.3 [22.0, 28.6] | +6.7 [3.4, 10.0] | +15.8 [13.2, 18.4] |

Rules: reports/TITLE_ANCHOR_AGENTS_RULES.md
