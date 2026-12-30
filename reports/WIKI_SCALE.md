# PairRepair among 5,233,329 Wikipedia introductions, evidence only

Share of questions with all gold evidence. Method frozen, no LLM.

| start | questions | before | next BM25 passage (control) | PairRepair, small corpus | PairRepair, all of Wikipedia | gain | minus control | questions changed |
|---|---|---|---|---|---|---|---|---|
| A. paper's plain RAG | 2500 | 74.7 | 74.8 | 89.2 | 83.7 | +9.0 [7.8, 10.1] | +8.9 [7.8, 10.1] | 57% |
| A. paper's best agent | 2500 | 68.5 | 71.6 | 85.8 | 78.9 | +10.4 [9.2, 11.6] | +7.3 [6.0, 8.6] | 58% |
| B. BM25 over all of Wikipedia | 1000 | 38.3 | 38.0 | - | 57.4 | +19.1 [16.7, 21.6] | +19.4 [16.9, 21.9] | 71% |

**A. paper's plain RAG: PASS**   gain +9.0 [7.8, 10.1] (needs at least +6.5, interval above 0), minus the control +8.9 [7.8, 10.1] (needs the interval above 0)
**A. paper's best agent: PASS**   gain +10.4 [9.2, 11.6] (needs at least +6.5, interval above 0), minus the control +7.3 [6.0, 8.6] (needs the interval above 0)
**B. BM25 over all of Wikipedia: PASS**   gain +19.1 [16.7, 21.6] (needs at least +6.5, interval above 0), minus the control +19.4 [16.9, 21.9] (needs the interval above 0)

| start | linked passages to choose from, median: small corpus / Wikipedia | all gold held or one link away | broke a complete set | gold article in the snapshot |
|---|---|---|---|---|
| A. paper's plain RAG | 54 / 1450 | 94.8 | 0.3 | 100.0 |
| A. paper's best agent | 35 / 1231 | 93.5 | 0.1 | 100.0 |
| B. BM25 over all of Wikipedia | - / 780 | 81.6 | 0.5 | 100.0 |

file sha256 17a06643f7b863ec1eb76c0d06e8ac6f7db0957a7bea68e84fb203825804e93e; evidence passages of the paper that are not in the snapshot: 0
Rules: reports/WIKI_SCALE_RULES.md. Better evidence is not yet a better answer: answers are a separate test.
