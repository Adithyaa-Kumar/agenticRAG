# Hand check of 100 answers

First study, plain RAG's evidence, 1,500 questions. EM -> accuracy corrected by hand.

| | plain prompt | agent's prompt | 'wrong' answers that are correct, plain | the same, agent's | agent's prompt minus plain, corrected |
|---|---|---|---|---|---|
| unsure counts as wrong | 43.7 -> 76.2 | 57.5 -> 67.0 | 58% of 45 | 22% of 45 | -9.3 [-19.0, 0.4] |
| unsure counts as correct | 43.7 -> 76.2 | 57.5 -> 67.0 | 58% of 45 | 22% of 45 | -9.3 [-19.0, 0.5] |

**NO REAL GAIN SHOWN** (EM alone: +13.8 [11.5, 16.1])
answers marked unsure: 0; 'right' answers marked not correct: 0 of 10
Rules: reports/HAND_CHECK_RULES.md
