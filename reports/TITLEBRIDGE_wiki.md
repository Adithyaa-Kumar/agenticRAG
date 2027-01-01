# PairRepair against TitleBridge, evidence only

Share of questions with all gold articles, percent. Same start and same number of passages in every row. Both methods frozen.

## All of Wikipedia, 1000 questions, 5,233,329 passages, BM25 start, 10 passages

| setting | same start | PairRepair | TitleBridge | TitleBridge, then PairRepair | PairRepair minus TitleBridge | PairRepair after TitleBridge, gain |
|---|---|---|---|---|---|---|
| all of Wikipedia | 38.3 | 57.4 | 57.3 | 63.3 | +0.1 [-2.4, 2.6] | +6.0 [4.3, 7.7] |

**B3. PAIRREPAIR MINUS TITLEBRIDGE: NO DIFFERENCE SHOWN**   +0.1 [-2.4, 2.6]
guard, same start as in the earlier run: 100.0% of 1000 questions; values of the earlier report: ok
passages changed per question, PairRepair / TitleBridge: 0.71 / 2.23

Rules: reports/TITLEBRIDGE_RULES.md, part 2
