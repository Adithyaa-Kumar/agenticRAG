# PairRepair beyond HotpotQA

## Evidence (share of questions with every gold passage among 10 passages)

| dataset | starting search | before | next result | KNIT-like, top 30 only | best possible inside the top 30 | PairRepair | changed | added passage was outside the top 30 |
|---|---|---|---|---|---|---|---|---|
| 2WikiMultiHopQA | BM25 | 40.9 | 40.4 (-0.5 [-1.5, 0.5]) | 44.7 (+3.8 [2.6, 5.1]) | 48.1 | 64.3 (+23.4 [20.8, 26.1]) | 62% | 55% |
| 2WikiMultiHopQA | hybrid | 46.7 | 47.2 (+0.5 [-0.5, 1.5]) | 51.2 (+4.5 [3.2, 5.8]) | 55.5 | 68.4 (+21.7 [19.2, 24.3]) | 60% | 50% |
| MuSiQue | BM25 | 16.5 | 16.0 (-0.5 [-1.3, 0.3]) | 19.5 (+3.0 [1.8, 4.3]) | 28.3 | 22.2 (+5.7 [4.2, 7.2]) | 79% | 66% |
| MuSiQue | hybrid | 26.7 | 27.3 (+0.6 [-0.5, 1.7]) | 30.0 (+3.3 [1.8, 4.8]) | 44.3 | 30.6 (+3.9 [2.5, 5.4]) | 73% | 57% |

## Answers (qwen2.5:7b, hybrid search start, same reader prompt everywhere)

| dataset | evidence | questions | all gold evidence | EM | F1 | EM change | wrong to right | right to wrong |
|---|---|---|---|---|---|---|---|---|
| 2WikiMultiHopQA | hybrid search, top 10 | 987 | 46.9 | 28.2 | 34.1 | - | - | - |
| 2WikiMultiHopQA | PairRepair (MAIN) | 987 | 68.4 | 34.8 | 42.2 | +6.6 [4.9, 8.4] | 7.8% | 1.2% |
| 2WikiMultiHopQA | joint selection inside the top 30 (KNIT-like) | 987 | 51.3 | 29.3 | 35.9 | +1.1 [-0.1, 2.3] | 2.4% | 1.3% |
| 2WikiMultiHopQA | control: next search result | 493 | 48.1 | 29.0 | 36.5 | +0.0 [-1.4, 1.4] | 1.4% | 1.4% |
| 2WikiMultiHopQA | ceiling: missing gold inserted | 493 | 99.8 | 38.1 | 47.7 | +9.1 [6.3, 12.0] | 10.3% | 1.2% |
| MuSiQue | hybrid search, top 10 | 1000 | 26.7 | 16.4 | 25.8 | - | - | - |
| MuSiQue | PairRepair (MAIN) | 1000 | 30.6 | 18.0 | 27.5 | +1.6 [0.4, 2.8] | 2.7% | 1.1% |
| MuSiQue | joint selection inside the top 30 (KNIT-like) | 1000 | 30.0 | 15.6 | 25.3 | -0.8 [-2.0, 0.4] | 1.5% | 2.3% |
| MuSiQue | control: next search result | 500 | 25.4 | 17.4 | 25.8 | +0.2 [-1.4, 1.8] | 1.8% | 1.6% |
| MuSiQue | ceiling: missing gold inserted | 500 | 100.0 | 29.6 | 40.1 | +12.4 [9.4, 15.4] | 12.8% | 0.4% |

**2WikiMultiHopQA: PASS**   PairRepair EM change +6.6 [4.9, 8.4] (needs the interval above 0 and at least +2.0)
   PairRepair minus the KNIT-like baseline, EM: +5.5 [3.5, 7.4] -> better
   evidence completed: 213 questions, EM 2.8 -> 32.9
   already complete: 462 questions, EM 49.8 -> 50.4
   still incomplete: 311 questions, EM 13.5 -> 12.9
   lost a gold passage: 1 questions, EM 0.0 -> 0.0
   by question type, EM change: bridge_comparison (234) -1.3, comparison (243) +1.2, compositional (402) +15.9, inference (108) +0.9

**MuSiQue: FAIL**   PairRepair EM change +1.6 [0.4, 2.8] (needs the interval above 0 and at least +2.0)
   PairRepair minus the KNIT-like baseline, EM: +2.4 [1.0, 3.9] -> better
   evidence completed: 48 questions, EM 12.5 -> 39.6
   already complete: 258 questions, EM 38.0 -> 38.8
   still incomplete: 685 questions, EM 8.5 -> 8.8
   lost a gold passage: 9 questions, EM 22.2 -> 11.1
   by question type, EM change: 2hop (518) +1.5, 3hop (316) +2.2, 4hop (166) +0.6

**OVERALL: PARTLY GENERAL: 2WikiMultiHopQA only**

left out because the original prompt does not fit: 13; changes skipped because the prompt would not fit: 8; prompts that look cut short: 0; largest prompt 3511 tokens; length limit: 0; aborted, scored as wrong: 0; unfinished answers per arm: none

Scope: Wikipedia-based sets whose passages carry titles. Each corpus is the union of its questions' passages, not all of Wikipedia. The KNIT-like row is my simplification, not the published system.
