# PairRepair among 5,233,329 Wikipedia introductions, evidence only

Share of questions with all gold evidence. Method frozen, no LLM.

| start | questions | before | next BM25 passage (control) | PairRepair, small corpus | PairRepair, all of Wikipedia | gain | minus control | questions changed |
|---|---|---|---|---|---|---|---|---|
| A. paper's plain RAG | 20 | 80.0 | 80.0 | 90.0 | 90.0 | +10.0 [0.0, 25.0] | +10.0 [0.0, 25.0] | 50% |
| A. paper's best agent | 20 | 70.0 | 70.0 | 85.0 | 80.0 | +10.0 [0.0, 25.0] | +10.0 [0.0, 25.0] | 50% |
| B. BM25 over all of Wikipedia | 20 | 25.0 | 25.0 | - | 50.0 | +25.0 [10.0, 45.0] | +25.0 [10.0, 45.0] | 75% |

**A. paper's plain RAG: TRIAL SIZE, NOT A RESULT: FAIL**   gain +10.0 [0.0, 25.0] (needs at least +6.5, interval above 0), minus the control +10.0 [0.0, 25.0] (needs the interval above 0)
**A. paper's best agent: TRIAL SIZE, NOT A RESULT: FAIL**   gain +10.0 [0.0, 25.0] (needs at least +6.5, interval above 0), minus the control +10.0 [0.0, 25.0] (needs the interval above 0)
**B. BM25 over all of Wikipedia: TRIAL SIZE, NOT A RESULT: PASS**   gain +25.0 [10.0, 45.0] (needs at least +6.5, interval above 0), minus the control +25.0 [10.0, 45.0] (needs the interval above 0)

| start | linked passages to choose from, median: small corpus / Wikipedia | all gold held or one link away | broke a complete set | gold article in the snapshot |
|---|---|---|---|---|
| A. paper's plain RAG | 55 / 1436 | 90.0 | 0.0 | 100.0 |
| A. paper's best agent | 40 / 1235 | 85.0 | 0.0 | 100.0 |
| B. BM25 over all of Wikipedia | - / 847 | 75.0 | 0.0 | 100.0 |

file sha256 17a06643f7b863ec1eb76c0d06e8ac6f7db0957a7bea68e84fb203825804e93e; evidence passages of the paper that are not in the snapshot: 0
Rules: reports/WIKI_SCALE_RULES.md. Better evidence is not yet a better answer: answers are a separate test.
