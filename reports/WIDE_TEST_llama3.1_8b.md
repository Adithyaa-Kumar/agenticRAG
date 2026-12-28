# PairRepair beyond HotpotQA

## Evidence (share of questions with every gold passage among 10 passages)

| dataset | starting search | before | next result | KNIT-like, top 30 only | best possible inside the top 30 | PairRepair | changed | added passage was outside the top 30 |
|---|---|---|---|---|---|---|---|---|
| 2WikiMultiHopQA | BM25 | 40.9 | 40.4 (-0.5 [-1.5, 0.5]) | 44.7 (+3.8 [2.6, 5.1]) | 48.1 | 64.3 (+23.4 [20.8, 26.1]) | 62% | 55% |
| 2WikiMultiHopQA | hybrid | 46.7 | 47.2 (+0.5 [-0.5, 1.5]) | 51.2 (+4.5 [3.2, 5.8]) | 55.5 | 68.4 (+21.7 [19.2, 24.3]) | 60% | 50% |
| MuSiQue | BM25 | 16.5 | 16.0 (-0.5 [-1.3, 0.3]) | 19.5 (+3.0 [1.8, 4.3]) | 28.3 | 22.2 (+5.7 [4.2, 7.2]) | 79% | 66% |
| MuSiQue | hybrid | 26.7 | 27.3 (+0.6 [-0.5, 1.7]) | 30.0 (+3.3 [1.8, 4.8]) | 44.3 | 30.6 (+3.9 [2.5, 5.4]) | 73% | 57% |

## Answers (llama3.1:8b, hybrid search start, same reader prompt everywhere)

| dataset | evidence | questions | all gold evidence | EM | F1 | EM change | wrong to right | right to wrong |
|---|---|---|---|---|---|---|---|---|
| 2WikiMultiHopQA | hybrid search, top 10 | 987 | 46.9 | 25.8 | 32.9 | - | - | - |
| 2WikiMultiHopQA | PairRepair (MAIN) | 987 | 68.4 | 29.3 | 37.4 | +3.4 [1.8, 5.1] | 5.2% | 1.7% |
| MuSiQue | hybrid search, top 10 | 1000 | 26.7 | 15.9 | 26.1 | - | - | - |
| MuSiQue | PairRepair (MAIN) | 1000 | 30.6 | 15.7 | 25.7 | -0.2 [-1.2, 0.8] | 1.1% | 1.3% |

**2WikiMultiHopQA: PASS**   PairRepair EM change +3.4 [1.8, 5.1] (needs the interval above 0 and at least +2.0)
   evidence completed: 213 questions, EM 1.9 -> 21.6
   already complete: 462 questions, EM 37.7 -> 36.6
   still incomplete: 311 questions, EM 24.8 -> 23.8
   lost a gold passage: 1 questions, EM 0.0 -> 0.0
   by question type, EM change: bridge_comparison (234) -1.3, comparison (243) -1.6, compositional (402) +9.5, inference (108) +2.8

**MuSiQue: FAIL**   PairRepair EM change -0.2 [-1.2, 0.8] (needs the interval above 0 and at least +2.0)
   evidence completed: 48 questions, EM 10.4 -> 16.7
   already complete: 258 questions, EM 34.9 -> 34.1
   still incomplete: 685 questions, EM 8.9 -> 8.6
   lost a gold passage: 9 questions, EM 33.3 -> 22.2
   by question type, EM change: 2hop (518) +0.2, 3hop (316) -0.9, 4hop (166) +0.0

**OVERALL: PARTLY GENERAL: 2WikiMultiHopQA only**

left out because the original prompt does not fit: 13; changes skipped because the prompt would not fit: 2; prompts that look cut short: 0; largest prompt 3227 tokens; length limit: 23; aborted, scored as wrong: 3; unfinished answers per arm: 2WikiMultiHopQA main 8, 2WikiMultiHopQA original 7, MuSiQue main 6, MuSiQue original 9

Scope: Wikipedia-based sets whose passages carry titles. Each corpus is the union of its questions' passages, not all of Wikipedia. The KNIT-like row is my simplification, not the published system.
