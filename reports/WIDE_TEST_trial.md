# PairRepair beyond HotpotQA

## Evidence (share of questions with every gold passage among 10 passages)

| dataset | starting search | before | next result | KNIT-like, top 30 only | best possible inside the top 30 | PairRepair | changed | added passage was outside the top 30 |
|---|---|---|---|---|---|---|---|---|
| 2WikiMultiHopQA | BM25 | 60.0 | 40.0 (-20.0 [-60.0, 0.0]) | 60.0 (+0.0 [0.0, 0.0]) | 60.0 | 60.0 (+0.0 [0.0, 0.0]) | 60% | 60% |
| 2WikiMultiHopQA | hybrid | 60.0 | 60.0 (+0.0 [0.0, 0.0]) | 80.0 (+20.0 [0.0, 60.0]) | 80.0 | 60.0 (+0.0 [0.0, 0.0]) | 60% | 60% |
| MuSiQue | BM25 | 40.0 | 20.0 (-20.0 [-60.0, 0.0]) | 40.0 (+0.0 [0.0, 0.0]) | 40.0 | 60.0 (+20.0 [-40.0, 80.0]) | 80% | 80% |
| MuSiQue | hybrid | 20.0 | 20.0 (+0.0 [0.0, 0.0]) | 20.0 (+0.0 [0.0, 0.0]) | 40.0 | 40.0 (+20.0 [0.0, 60.0]) | 100% | 60% |

## Answers (qwen2.5:7b, hybrid search start, same reader prompt everywhere)

| dataset | evidence | questions | all gold evidence | EM | F1 | EM change | wrong to right | right to wrong |
|---|---|---|---|---|---|---|---|---|
| 2WikiMultiHopQA | hybrid search, top 10 | 4 | 75.0 | 75.0 | 75.0 | - | - | - |
| 2WikiMultiHopQA | PairRepair (MAIN) | 4 | 75.0 | 75.0 | 75.0 | +0.0 [0.0, 0.0] | 0.0% | 0.0% |
| 2WikiMultiHopQA | joint selection inside the top 30 (KNIT-like) | 4 | 75.0 | 50.0 | 50.0 | -25.0 [-75.0, 0.0] | 0.0% | 25.0% |
| 2WikiMultiHopQA | control: next search result | 4 | 75.0 | 75.0 | 75.0 | +0.0 [0.0, 0.0] | 0.0% | 0.0% |
| 2WikiMultiHopQA | ceiling: missing gold inserted | 4 | 100.0 | 75.0 | 75.0 | +0.0 [0.0, 0.0] | 0.0% | 0.0% |
| MuSiQue | hybrid search, top 10 | 5 | 20.0 | 0.0 | 13.3 | - | - | - |
| MuSiQue | PairRepair (MAIN) | 5 | 40.0 | 40.0 | 40.0 | +40.0 [0.0, 80.0] | 40.0% | 0.0% |
| MuSiQue | joint selection inside the top 30 (KNIT-like) | 5 | 20.0 | 0.0 | 13.3 | +0.0 [0.0, 0.0] | 0.0% | 0.0% |
| MuSiQue | control: next search result | 5 | 20.0 | 20.0 | 33.3 | +20.0 [0.0, 60.0] | 20.0% | 0.0% |
| MuSiQue | ceiling: missing gold inserted | 5 | 100.0 | 60.0 | 60.0 | +60.0 [20.0, 100.0] | 60.0% | 0.0% |

**2WikiMultiHopQA: TRIAL SIZE, NOT A RESULT: FAIL**   PairRepair EM change +0.0 [0.0, 0.0] (needs the interval above 0 and at least +2.0)
   PairRepair minus the KNIT-like baseline, EM: +25.0 [0.0, 75.0] -> no difference shown
   already complete: 3 questions, EM 100.0 -> 100.0
   still incomplete: 1 questions, EM 0.0 -> 0.0
   by question type, EM change: bridge_comparison (1) +0.0, comparison (2) +0.0, compositional (1) +0.0

**MuSiQue: TRIAL SIZE, NOT A RESULT: FAIL**   PairRepair EM change +40.0 [0.0, 80.0] (needs the interval above 0 and at least +2.0)
   PairRepair minus the KNIT-like baseline, EM: +40.0 [0.0, 80.0] -> no difference shown
   evidence completed: 1 questions, EM 0.0 -> 100.0
   already complete: 1 questions, EM 0.0 -> 0.0
   still incomplete: 3 questions, EM 0.0 -> 33.3
   by question type, EM change: 2hop (4) +25.0, 3hop (1) +100.0

**OVERALL: TRIAL SIZE, NOT A RESULT: NOT GENERAL**

left out because the original prompt does not fit: 1; changes skipped because the prompt would not fit: 0; prompts that look cut short: 0; largest prompt 2439 tokens; length limit: 0; aborted, scored as wrong: 0

Scope: Wikipedia-based sets whose passages carry titles. Each corpus is the union of its questions' passages, not all of Wikipedia. The KNIT-like row is my simplification, not the published system.
