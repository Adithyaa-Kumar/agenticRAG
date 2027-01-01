# PairRepair against TitleBridge, evidence only

Share of questions with all gold articles, percent. Same start and same number of passages in every row. Both methods frozen.

## Second agent study, 1000 questions, 91350 passages of 100 words

| setting | plain RAG | plain RAG + PairRepair | full agent | same start | PairRepair | TitleBridge | TitleBridge, then PairRepair | PairRepair minus TitleBridge | PairRepair after TitleBridge, gain |
|---|---|---|---|---|---|---|---|---|---|
| size of the full agent | 37.1 | 68.2 | 45.6 | 45.3 | 72.9 | 64.1 | 74.9 | +8.8 [6.2, 11.4] | +10.8 [8.9, 12.9] |
| 5 passages | 29.4 | 61.4 |  | 37.2 | 67.1 | 50.9 | 66.8 | +16.2 [13.3, 19.1] | +15.9 [13.6, 18.3] |

**B1. PAIRREPAIR MINUS TITLEBRIDGE, size of the full agent: BETTER**   +8.8 [6.2, 11.4]
**B2. PAIRREPAIR MINUS TITLEBRIDGE, 5 passages: BETTER**   +16.2 [13.3, 19.1]
**B4. TITLEBRIDGE MINUS THE FULL AGENT: BETTER**   +18.5 [15.2, 21.8]
guard, values of the earlier report: ok
passages changed per question, PairRepair / TitleBridge: size of the full agent 0.67 / 1.85; 5 passages 0.73 / 1.77

Rules: reports/TITLEBRIDGE_RULES.md, part 2
