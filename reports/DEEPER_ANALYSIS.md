# Deeper views of the finished tests

Saved answers only. Everything here was computed after the verdicts were known: descriptive, no claim rests on it alone.
71,671 graded answers (an answer used in several comparisons counts each time).

## 1. Exchange test, 1,500 questions: further measures

| evidence / prompt | EM | F1 | precision | recall | contains | words, mean | words, median | over 10 words | seconds per answer | prompt tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| plain|plain | 43.7 | 54.4 | 53.1 | 69.3 | 66.3 | 9.8 | 3 | 30.9 | 1.9 | 1373 |
| plain|agent | 57.5 | 65.4 | 66.3 | 66.5 | 62.3 | 2.3 | 2 | 0.7 | 4.4 | 1611 |
| agent|plain | 41.1 | 52.0 | 50.9 | 66.2 | 63.8 | 9.4 | 3 | 30.3 | 1.7 | 1165 |
| agent|agent | 56.8 | 64.2 | 65.3 | 65.1 | 60.8 | 2.3 | 2 | 0.7 | 4.2 | 1466 |

| effect on | as published | evidence only | prompt only |
|---|---|---|---|
| EM | +13.1 [10.6, 15.6] | -0.7 [-2.7, 1.2] | +13.8 [11.5, 16.1] |
| F1 | +9.8 [7.6, 12.1] | -1.2 [-3.0, 0.8] | +11.0 [9.0, 13.0] |
| precision | +12.2 [9.9, 14.6] | -0.9 [-2.9, 1.0] | +13.2 [11.1, 15.3] |
| recall | -4.1 [-6.3, -1.9] | -1.4 [-3.3, 0.5] | -2.7 [-4.6, -0.9] |
| contains | -5.5 [-7.7, -3.3] | -1.5 [-3.5, 0.5] | -3.9 [-5.9, -2.1] |

share of answers with 1 / 2 / 3 / 4-5 / 6-10 / 11-20 / more than 20 words, evidence of plain RAG: plain prompt 21.7 / 24.5 / 10.5 / 5.5 / 6.9 / 13.7 / 17.2; agent prompt 32.1 / 39.7 / 16.5 / 7.6 / 3.4 / 0.7 / 0.0

| group | questions | EM: plain|plain | plain|agent | agent|plain | agent|agent | evidence effect | prompt effect | as published |
|---|---|---|---|---|---|---|---|---|
| type bridge | 1208 | 45.9 | 55.9 | 43.3 | 54.3 | -1.6 [-3.7, 0.7] | +9.9 [7.5, 12.3] | +8.4 [5.6, 11.1] |
| type comparison | 292 | 34.6 | 64.4 | 31.8 | 67.1 | +2.7 [-1.4, 7.2] | +29.8 [23.3, 36.0] | +32.5 [26.7, 38.4] |
| level easy | 318 | 48.7 | 57.2 | 48.4 | 58.2 | +0.9 [-2.8, 4.7] | +8.5 [4.1, 12.9] | +9.4 [4.7, 14.2] |
| level medium | 930 | 45.6 | 61.8 | 42.3 | 60.1 | -1.7 [-4.3, 1.0] | +16.2 [13.1, 19.4] | +14.5 [11.2, 17.8] |
| level hard | 252 | 30.6 | 42.1 | 27.4 | 42.9 | +0.8 [-4.0, 5.6] | +11.5 [6.0, 17.1] | +12.3 [6.3, 18.3] |
| sample 0 | 500 | 41.6 | 58.4 | 39.8 | 58.4 | +0.0 [-3.2, 3.4] | +16.8 [12.8, 20.8] | +16.8 [12.4, 21.2] |
| sample 1 | 500 | 46.2 | 56.6 | 44.0 | 55.6 | -1.0 [-4.4, 2.4] | +10.4 [6.4, 14.4] | +9.4 [5.2, 13.6] |
| sample 2 | 500 | 43.4 | 57.6 | 39.4 | 56.4 | -1.2 [-4.6, 2.2] | +14.2 [10.0, 18.4] | +13.0 [8.4, 17.6] |

## 2. Who holds the complete evidence, and the exact match that follows (same prompt, same reader)

| study | complete in | questions | share | EM plain RAG | EM agent | agent minus plain RAG |
|---|---|---|---|---|---|---|
| first | both | 937 | 62.5 | 68.2 | 69.4 | +1.2 [-1.0, 3.2] |
| first | plain RAG only | 189 | 12.6 | 73.0 | 43.9 | -29.1 [-36.5, -21.7] |
| first | agent only | 100 | 6.7 | 35.0 | 62.0 | +27.0 [17.0, 37.0] |
| first | neither | 274 | 18.3 | 18.6 | 20.8 | +2.2 [-1.1, 5.5] |
| second, same number of passages | both | 310 | 31.0 | 55.2 | 53.9 | -1.3 [-4.8, 2.3] |
| second, same number of passages | plain RAG only | 61 | 6.1 | 52.5 | 45.9 | -6.6 [-18.0, 4.9] |
| second, same number of passages | agent only | 146 | 14.6 | 17.8 | 53.4 | +35.6 [27.4, 43.8] |
| second, same number of passages | neither | 483 | 48.3 | 21.3 | 21.9 | +0.6 [-1.4, 2.7] |
| second, two searches | both | 343 | 34.3 | 53.6 | 52.8 | -0.9 [-3.2, 1.5] |
| second, two searches | plain RAG only | 29 | 2.9 | 37.9 | 13.8 | -24.1 [-41.4, -10.3] |
| second, two searches | agent only | 230 | 23.0 | 21.3 | 56.1 | +34.8 [28.3, 41.7] |
| second, two searches | neither | 398 | 39.8 | 20.6 | 19.6 | -1.0 [-3.5, 1.3] |

## 3. PairRepair, every answer test, further measures

| test | reader | questions | complete evidence | EM | F1 | contains | gain evidence | gain EM | gain F1 | gain contains | wrong to right | right to wrong |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| First study, plain RAG | qwen | 1500 | 75.1 -> 89.7 | 57.5 -> 62.1 | 65.4 -> 70.5 | 62.3 -> 67.3 | +14.6 [12.8, 16.4] | +4.6 [3.4, 5.9] | +5.1 [3.9, 6.4] | +4.9 [3.7, 6.2] | 81 | 12 |
| First study, best agent | qwen | 1500 | 69.1 -> 86.0 | 56.8 -> 62.3 | 64.2 -> 70.4 | 60.8 -> 67.1 | +16.9 [15.0, 18.7] | +5.5 [4.3, 6.8] | +6.2 [4.9, 7.5] | +6.3 [5.0, 7.7] | 91 | 8 |
| First study, other 998, plain RAG | qwen | 998 | 74.1 -> 88.4 | 57.9 -> 64.4 | 65.4 -> 72.1 | 61.6 -> 68.2 | +14.2 [12.1, 16.4] | +6.5 [5.0, 8.1] | +6.7 [5.2, 8.3] | +6.6 [5.0, 8.2] | 68 | 3 |
| First study, other 998, plain RAG | llama | 998 | 74.1 -> 88.4 | 51.0 -> 55.7 | 60.9 -> 65.3 | 60.2 -> 64.8 | +14.2 [12.1, 16.4] | +4.7 [3.3, 6.2] | +4.4 [3.1, 5.8] | +4.6 [3.2, 6.1] | 52 | 5 |
| Wikipedia, plain RAG | qwen | 2498 | 74.7 -> 83.7 | 57.7 -> 61.2 | 65.4 -> 69.1 | 62.0 -> 65.9 | +9.0 [7.8, 10.2] | +3.6 [2.6, 4.5] | +3.7 [2.8, 4.6] | +3.8 [2.9, 4.7] | 117 | 28 |
| Wikipedia, best agent | qwen | 2498 | 68.5 -> 78.9 | 56.2 -> 60.0 | 63.7 -> 67.7 | 60.4 -> 64.3 | +10.4 [9.2, 11.6] | +3.8 [2.9, 4.7] | +4.0 [3.1, 4.8] | +3.9 [3.0, 4.8] | 114 | 20 |
| Wikipedia, BM25 | qwen | 1000 | 38.3 -> 57.4 | 44.4 -> 52.6 | 52.0 -> 60.5 | 48.0 -> 56.5 | +19.1 [16.7, 21.6] | +8.2 [6.3, 10.1] | +8.5 [6.6, 10.4] | +8.5 [6.5, 10.5] | 91 | 9 |
| Wikipedia, BM25 | llama | 1000 | 38.3 -> 57.4 | 41.1 -> 46.8 | 50.3 -> 55.9 | 50.0 -> 55.8 | +19.1 [16.7, 21.6] | +5.7 [4.1, 7.4] | +5.6 [4.1, 7.2] | +5.8 [4.2, 7.5] | 66 | 9 |
| Second study, plain RAG | qwen | 1000 | 37.1 -> 68.2 | 33.2 -> 44.8 | 42.2 -> 54.8 | 36.8 -> 48.9 | +31.1 [28.3, 34.0] | +11.6 [9.4, 13.8] | +12.6 [10.4, 14.8] | +12.1 [9.9, 14.4] | 128 | 12 |
| Second study, full agent | qwen | 1000 | 45.6 -> 70.7 | 37.9 -> 46.0 | 48.2 -> 56.8 | 41.5 -> 49.8 | +25.1 [22.4, 27.8] | +8.1 [6.2, 10.1] | +8.6 [6.7, 10.6] | +8.3 [6.5, 10.3] | 93 | 12 |
| Second study, plain RAG* | qwen | 1000 | 37.2 -> 68.3 | 32.6 -> 43.4 | 42.0 -> 55.0 | 36.1 -> 47.9 | +31.1 [28.3, 34.0] | +10.8 [8.7, 13.0] | +13.0 [10.9, 15.2] | +11.8 [9.7, 14.0] | 119 | 11 |
| Second study, two searches* | qwen | 1000 | 57.3 -> 75.5 | 39.2 -> 45.2 | 49.8 -> 56.3 | 43.3 -> 49.4 | +18.2 [15.8, 20.7] | +6.0 [4.4, 7.6] | +6.5 [5.0, 8.2] | +6.1 [4.5, 7.7] | 66 | 6 |
| Second study, Title Anchors | qwen | 1000 | 63.3 -> 76.0 | 42.9 -> 47.5 | 53.3 -> 58.2 | 47.2 -> 51.6 | +12.7 [10.5, 14.9] | +4.6 [3.0, 6.2] | +4.9 [3.3, 6.5] | +4.4 [2.8, 6.0] | 56 | 10 |
| 2Wiki, 987 | qwen | 987 | 46.9 -> 68.4 | 28.2 -> 34.8 | 34.1 -> 42.2 | 31.0 -> 41.2 | +21.5 [18.9, 24.1] | +6.6 [4.9, 8.4] | +8.1 [6.3, 10.0] | +10.2 [8.1, 12.4] | 77 | 12 |
| 2Wiki, 987 | llama | 987 | 46.9 -> 68.4 | 25.8 -> 29.3 | 32.9 -> 37.4 | 30.5 -> 36.3 | +21.5 [18.9, 24.1] | +3.4 [1.8, 5.1] | +4.5 [2.8, 6.2] | +5.8 [3.9, 7.6] | 51 | 17 |
| 2Wiki, 736 | qwen | 736 | 46.6 -> 65.2 | 25.8 -> 31.7 | 31.9 -> 39.5 | 28.4 -> 37.0 | +18.6 [15.9, 21.6] | +5.8 [3.9, 7.9] | +7.6 [5.6, 9.8] | +8.6 [6.4, 10.9] | 50 | 7 |
| 2Wiki, 736 | llama | 736 | 46.6 -> 65.2 | 27.4 -> 28.9 | 35.3 -> 38.7 | 31.2 -> 36.1 | +18.6 [15.9, 21.6] | +1.5 [-0.3, 3.3] | +3.3 [1.6, 5.1] | +4.9 [2.9, 6.9] | 27 | 16 |
| 2Wiki, Title Anchors | qwen | 1000 | 94.1 -> 95.3 | 34.8 -> 35.3 | 42.8 -> 43.3 | 42.0 -> 42.6 | +1.2 [0.5, 2.0] | +0.5 [-0.1, 1.2] | +0.4 [-0.2, 1.1] | +0.6 [-0.1, 1.3] | 8 | 3 |
| MuSiQue | qwen | 1000 | 26.7 -> 30.6 | 16.4 -> 18.0 | 25.8 -> 27.5 | 19.4 -> 21.5 | +3.9 [2.5, 5.4] | +1.6 [0.4, 2.8] | +1.7 [0.6, 2.9] | +2.1 [0.9, 3.4] | 27 | 11 |
| MuSiQue | llama | 1000 | 26.7 -> 30.6 | 15.9 -> 15.7 | 26.1 -> 25.7 | 20.3 -> 20.0 | +3.9 [2.5, 5.4] | -0.2 [-1.2, 0.8] | -0.4 [-1.4, 0.5] | -0.3 [-1.5, 0.9] | 11 | 13 |

| test | reader | already complete: share, EM | completed by the repair: share, EM | still incomplete: share, EM | lost: share |
|---|---|---|---|---|---|
| First study, plain RAG | qwen | 74.9%, 69.1 -> 69.2 | 14.8%, 24.8 -> 55.9 | 10.1%, 20.4 -> 20.4 | 0.2% |
| First study, best agent | qwen | 69.1%, 68.7 -> 68.4 | 16.9%, 29.6 -> 64.0 | 14.0%, 31.0 -> 30.5 | 0.0% |
| First study, other 998, plain RAG | qwen | 74.1%, 70.1 -> 70.1 | 14.2%, 23.2 -> 66.2 | 11.6%, 22.4 -> 25.9 | 0.0% |
| First study, other 998, plain RAG | llama | 74.1%, 60.5 -> 60.9 | 14.2%, 22.5 -> 51.4 | 11.6%, 25.0 -> 27.6 | 0.0% |
| Wikipedia, plain RAG | qwen | 74.4%, 69.5 -> 69.6 | 9.3%, 27.6 -> 65.9 | 16.0%, 20.2 -> 20.8 | 0.3% |
| Wikipedia, best agent | qwen | 68.4%, 68.3 -> 68.0 | 10.5%, 30.4 -> 66.5 | 21.0%, 29.4 -> 30.2 | 0.1% |
| Wikipedia, BM25 | qwen | 37.8%, 73.5 -> 73.3 | 19.6%, 29.1 -> 67.9 | 42.1%, 25.2 -> 27.3 | 0.5% |
| Wikipedia, BM25 | llama | 37.8%, 64.0 -> 63.8 | 19.6%, 32.7 -> 58.7 | 42.1%, 24.0 -> 26.1 | 0.5% |
| Second study, plain RAG | qwen | 36.8%, 54.9 -> 55.2 | 31.4%, 19.1 -> 57.3 | 31.5%, 21.9 -> 20.6 | 0.3% |
| Second study, full agent | qwen | 45.4%, 54.0 -> 54.6 | 25.3%, 24.9 -> 56.9 | 29.1%, 24.4 -> 23.4 | 0.2% |
| Second study, plain RAG* | qwen | 37.1%, 52.6 -> 53.1 | 31.2%, 19.2 -> 53.5 | 31.6%, 22.5 -> 22.2 | 0.1% |
| Second study, two searches* | qwen | 57.2%, 54.2 -> 54.7 | 18.3%, 23.0 -> 53.0 | 24.4%, 16.4 -> 17.2 | 0.1% |
| Second study, Title Anchors | qwen | 62.5%, 55.8 -> 56.0 | 13.5%, 23.7 -> 56.3 | 23.2%, 18.5 -> 19.8 | 0.8% |
| 2Wiki, 987 | qwen | 46.8%, 49.8 -> 50.4 | 21.6%, 2.8 -> 32.9 | 31.5%, 13.5 -> 12.9 | 0.1% |
| 2Wiki, 987 | llama | 46.8%, 37.7 -> 36.6 | 21.6%, 1.9 -> 21.6 | 31.5%, 24.8 -> 23.8 | 0.1% |
| 2Wiki, 736 | qwen | 46.5%, 46.2 -> 46.8 | 18.8%, 2.9 -> 33.3 | 34.6%, 11.0 -> 10.6 | 0.1% |
| 2Wiki, 736 | llama | 46.5%, 39.5 -> 39.2 | 18.8%, 7.2 -> 22.5 | 34.6%, 22.4 -> 18.8 | 0.1% |
| 2Wiki, Title Anchors | qwen | 94.0%, 36.5 -> 36.7 | 1.3%, 7.7 -> 30.8 | 4.6%, 8.7 -> 8.7 | 0.1% |
| MuSiQue | qwen | 25.8%, 38.0 -> 38.8 | 4.8%, 12.5 -> 39.6 | 68.5%, 8.5 -> 8.8 | 0.9% |
| MuSiQue | llama | 25.8%, 34.9 -> 34.1 | 4.8%, 10.4 -> 16.7 | 68.5%, 8.9 -> 8.6 | 0.9% |

Over the 18 tests without Title Anchors: EM gain per point of evidence gain 0.32 (line through the origin), correlation 0.84. The tests share questions, so this is a description and not a test.

## 4. By type of question

| test | reader | type | questions | complete evidence | EM | gain EM | gain F1 |
|---|---|---|---|---|---|---|---|
| First study, plain RAG | qwen | bridge | 1208 | 69.6 -> 87.7 | 55.9 -> 61.6 | +5.7 [4.3, 7.2] | +6.4 [5.0, 7.9] |
| First study, plain RAG | qwen | comparison | 292 | 97.6 -> 97.6 | 64.4 -> 64.4 | +0.0 [-1.7, 2.1] | -0.3 [-2.2, 1.5] |
| First study, best agent | qwen | bridge | 1208 | 62.7 -> 83.7 | 54.3 -> 61.3 | +7.0 [5.5, 8.6] | +7.7 [6.2, 9.3] |
| First study, best agent | qwen | comparison | 292 | 95.5 -> 95.5 | 67.1 -> 66.4 | -0.7 [-2.1, 0.7] | -0.2 [-1.5, 1.0] |
| First study, other 998, plain RAG | qwen | bridge | 826 | 69.4 -> 86.6 | 56.7 -> 64.6 | +8.0 [6.2, 9.9] | +8.1 [6.3, 10.1] |
| First study, other 998, plain RAG | qwen | comparison | 172 | 97.1 -> 97.1 | 64.0 -> 63.4 | -0.6 [-1.7, 0.0] | -0.1 [-0.9, 0.6] |
| First study, other 998, plain RAG | llama | bridge | 826 | 69.4 -> 86.6 | 51.7 -> 57.0 | +5.3 [3.8, 7.0] | +5.2 [3.7, 6.8] |
| First study, other 998, plain RAG | llama | comparison | 172 | 97.1 -> 97.1 | 47.7 -> 49.4 | +1.7 [-1.7, 5.2] | +0.8 [-2.1, 3.7] |
| Wikipedia, BM25 | qwen | bridge | 828 | 35.7 -> 59.2 | 42.0 -> 51.8 | +9.8 [7.6, 12.1] | +10.2 [8.0, 12.5] |
| Wikipedia, BM25 | qwen | comparison | 172 | 50.6 -> 48.8 | 55.8 -> 56.4 | +0.6 [-1.7, 2.9] | +0.4 [-1.8, 2.7] |
| Wikipedia, BM25 | llama | bridge | 828 | 35.7 -> 59.2 | 41.9 -> 49.2 | +7.2 [5.4, 9.2] | +7.2 [5.5, 9.1] |
| Wikipedia, BM25 | llama | comparison | 172 | 50.6 -> 48.8 | 37.2 -> 35.5 | -1.7 [-4.7, 0.6] | -2.2 [-4.4, -0.3] |
| Second study, plain RAG | qwen | bridge | 799 | 31.2 -> 70.2 | 26.0 -> 40.8 | +14.8 [12.3, 17.4] | +16.4 [13.8, 19.0] |
| Second study, plain RAG | qwen | comparison | 201 | 60.7 -> 60.2 | 61.7 -> 60.7 | -1.0 [-4.5, 2.5] | -2.5 [-5.8, 0.8] |
| Second study, full agent | qwen | bridge | 799 | 40.6 -> 72.0 | 32.5 -> 42.2 | +9.6 [7.4, 12.0] | +10.6 [8.3, 13.0] |
| Second study, full agent | qwen | comparison | 201 | 65.7 -> 65.7 | 59.2 -> 61.2 | +2.0 [-0.5, 5.0] | +0.5 [-2.3, 3.4] |
| Second study, plain RAG* | qwen | bridge | 799 | 31.3 -> 70.3 | 25.4 -> 39.3 | +13.9 [11.5, 16.4] | +16.4 [13.9, 18.9] |
| Second study, plain RAG* | qwen | comparison | 201 | 60.7 -> 60.2 | 61.2 -> 59.7 | -1.5 [-5.0, 2.0] | -0.3 [-3.5, 2.8] |
| Second study, two searches* | qwen | bridge | 799 | 54.6 -> 77.3 | 34.3 -> 41.4 | +7.1 [5.3, 9.0] | +7.8 [5.9, 9.7] |
| Second study, two searches* | qwen | comparison | 201 | 68.2 -> 68.2 | 58.7 -> 60.2 | +1.5 [-1.0, 4.0] | +1.5 [-1.1, 4.2] |
| 2Wiki, 987 | qwen | bridge_comparison | 234 | 1.3 -> 9.4 | 20.1 -> 18.8 | -1.3 [-5.1, 2.6] | -1.6 [-5.3, 2.1] |
| 2Wiki, 987 | qwen | comparison | 243 | 100.0 -> 100.0 | 68.3 -> 69.5 | +1.2 [-0.4, 3.3] | +1.2 [-0.4, 3.3] |
| 2Wiki, 987 | qwen | compositional | 402 | 39.1 -> 81.6 | 13.7 -> 29.6 | +15.9 [12.4, 19.7] | +19.7 [16.1, 23.4] |
| 2Wiki, 987 | qwen | inference | 108 | 55.6 -> 75.9 | 9.3 -> 10.2 | +0.9 [0.0, 2.8] | +1.8 [-0.1, 4.4] |
| 2Wiki, 987 | llama | bridge_comparison | 234 | 1.3 -> 9.4 | 34.6 -> 33.3 | -1.3 [-5.1, 2.1] | -1.3 [-5.0, 2.2] |
| 2Wiki, 987 | llama | comparison | 243 | 100.0 -> 100.0 | 48.6 -> 46.9 | -1.6 [-3.7, 0.0] | -1.7 [-3.7, 0.1] |
| 2Wiki, 987 | llama | compositional | 402 | 39.1 -> 81.6 | 10.4 -> 19.9 | +9.5 [6.7, 12.4] | +12.2 [9.1, 15.5] |
| 2Wiki, 987 | llama | inference | 108 | 55.6 -> 75.9 | 13.0 -> 15.7 | +2.8 [0.0, 6.5] | +2.1 [-1.1, 5.6] |
| MuSiQue | qwen | 2hop | 518 | 41.5 -> 47.1 | 18.5 -> 20.1 | +1.5 [0.0, 3.3] | +1.6 [0.1, 3.1] |
| MuSiQue | qwen | 3hop | 316 | 15.8 -> 18.7 | 17.1 -> 19.3 | +2.2 [-0.3, 4.7] | +2.7 [0.2, 5.3] |
| MuSiQue | qwen | 4hop | 166 | 1.2 -> 1.8 | 8.4 -> 9.0 | +0.6 [0.0, 1.8] | +0.2 [-1.0, 1.4] |
| MuSiQue | llama | 2hop | 518 | 41.5 -> 47.1 | 19.1 -> 19.3 | +0.2 [-1.2, 1.7] | -0.5 [-1.8, 0.8] |
| MuSiQue | llama | 3hop | 316 | 15.8 -> 18.7 | 14.9 -> 13.9 | -0.9 [-2.5, 0.6] | -0.9 [-2.7, 0.8] |
| MuSiQue | llama | 4hop | 166 | 1.2 -> 1.8 | 7.8 -> 7.8 | +0.0 [-1.8, 1.8] | +0.5 [-1.3, 2.6] |

## 5. Where the remaining errors are (percent of all questions)

| system | right | wrong although the evidence is complete: contains the reference | some words shared | nothing shared | wrong and evidence incomplete |
|---|---|---|---|---|---|
| First study, plain RAG | 57.5 | 4.5 | 7.1 | 11.7 | 19.2 |
| First study, plain RAG + PairRepair | 62.1 | 4.9 | 8.3 | 16.5 | 8.3 |
| First study, best agent | 56.8 | 3.4 | 7.0 | 11.3 | 21.5 |
| First study, best agent + PairRepair | 62.3 | 4.4 | 8.1 | 15.5 | 9.7 |
| Wikipedia, BM25 | 44.4 | 1.6 | 3.5 | 5.1 | 45.4 |
| Wikipedia, BM25 + PairRepair | 52.6 | 2.3 | 5.1 | 9.0 | 31.0 |
| Second study, plain RAG | 33.2 | 2.5 | 5.3 | 9.0 | 50.0 |
| Second study, plain RAG + PairRepair | 44.8 | 3.7 | 9.1 | 17.1 | 25.3 |
| Second study, full agent | 37.9 | 2.7 | 7.1 | 11.3 | 41.0 |
| Second study, full agent + PairRepair | 46.0 | 3.7 | 10.2 | 17.6 | 22.5 |
| Second study, plain RAG* | 32.6 | 2.3 | 5.9 | 9.5 | 49.7 |
| Second study, plain RAG* + PairRepair | 43.4 | 3.9 | 10.7 | 17.3 | 24.7 |
| Second study, two searches* | 39.2 | 3.6 | 9.2 | 13.5 | 34.5 |
| Second study, two searches* + PairRepair | 45.2 | 4.0 | 11.1 | 19.4 | 20.3 |
| Second study, Title Anchors | 42.9 | 3.6 | 9.0 | 15.3 | 29.2 |
| Second study, Title Anchors + PairRepair | 47.5 | 3.6 | 11.1 | 18.7 | 19.1 |
| 2Wiki, 987 | 28.2 | 2.8 | 4.3 | 16.5 | 48.2 |
| 2Wiki, 987 + PairRepair | 34.8 | 6.5 | 5.6 | 25.6 | 27.6 |
| 2Wiki, Title Anchors | 34.8 | 7.2 | 7.0 | 45.6 | 5.4 |
| 2Wiki, Title Anchors + PairRepair | 35.3 | 7.3 | 7.2 | 45.9 | 4.3 |
| MuSiQue | 16.4 | 2.5 | 3.9 | 10.3 | 66.9 |
| MuSiQue + PairRepair | 18.0 | 3.0 | 3.6 | 12.1 | 63.3 |

## 6. Link index

| collection | passages | links | per passage | without outgoing link, % | never named, % | named by more than 60 | most often named |
|---|---|---|---|---|---|---|---|
| First study | 46,319 | 193,279 | 4.2 | 6.4 | 67.4 | 484 | 2,612 |
| Second study | 91,350 | 692,055 | 7.6 | 3.3 | 51.8 | 1333 | 9,471 |
| 2WikiMultiHopQA | 6,119 | 4,758 | 0.8 | 51.6 | 69.1 | 5 | 406 |
| MuSiQue | 11,656 | 51,594 | 4.4 | 23.7 | 72.3 | 180 | 1,445 |

## 7. What the repair can reach and what it picks (the method's own links, 60 limit included)

| collection | start | questions | incomplete | of these, one article missing, % | all missing articles one link away, % | missing articles one link away, % | candidates, median | acts, %: all / incomplete / complete | added passage is a missing gold article, %: all changes / incomplete questions | selection time, ms: median / 95% |
|---|---|---|---|---|---|---|---|---|---|---|
| First study | plain, held out | 2500 | 632 | 93.0 | 82.6 | 79.0 | 54 | 42.4 / 89.4 / 26.5 | 35.2 / 66.0 | 0.9 / 1.9 |
| First study | agent, held out | 2500 | 787 | 95.9 | 83.9 | 81.2 | 35 | 42.5 / 85.5 / 22.8 | 40.9 / 64.6 | 0.7 / 1.6 |
| First study | plain, explored | 2500 | 638 | 90.9 | 80.7 | 76.3 | 53 | 41.0 / 86.8 / 25.3 | 35.5 / 65.7 | 1.0 / 2.0 |
| First study | agent, explored | 2500 | 812 | 95.3 | 82.4 | 79.9 | 35 | 43.6 / 84.9 / 23.8 | 43.5 / 68.9 | 0.7 / 1.5 |
| Second study | plain | 1000 | 629 | 84.6 | 65.7 | 60.9 | 57 | 72.0 / 90.0 / 41.5 | 45.7 / 58.1 | 1.8 / 3.5 |
| Second study | agent | 1000 | 544 | 82.7 | 63.6 | 59.1 | 58 | 66.0 / 89.7 / 37.7 | 40.5 / 54.7 | 1.9 / 3.7 |
| 2WikiMultiHopQA | BM25 | 1000 | 591 | 67.0 | 94.6 | 95.1 | 7 | 61.7 / 81.0 / 33.7 | 63.0 / 81.2 | 0.3 / 0.5 |
| 2WikiMultiHopQA | hybrid | 1000 | 533 | 66.6 | 96.8 | 97.6 | 11 | 59.9 / 81.8 / 34.9 | 60.4 / 83.0 | 0.4 / 0.6 |
| MuSiQue | BM25 | 1000 | 835 | 58.6 | 30.9 | 35.2 | 42 | 78.8 / 83.4 / 55.8 | 11.3 / 12.8 | 0.9 / 2.0 |
| MuSiQue | hybrid | 1000 | 733 | 65.1 | 33.7 | 38.9 | 56 | 72.8 / 77.6 / 59.6 | 9.5 / 12.1 | 1.1 / 2.3 |

## 8. Rank of the added gold passage in the full search result, where the repair added one

| collection | start | search | cases | median rank | within 10 | 20 | 30 | 100 | 1,000, % |
|---|---|---|---|---|---|---|---|---|---|
| First study | plain, held out | BM25 | 373 | 23 | 34 | 49 | 52 | 66 | 89 |
| First study | agent, held out | BM25 | 435 | 23 | 35 | 48 | 53 | 70 | 90 |
| First study | plain, explored | BM25 | 364 | 24 | 36 | 46 | 54 | 68 | 90 |
| First study | agent, explored | BM25 | 475 | 21 | 37 | 49 | 56 | 71 | 92 |
| Second study | plain | BM25 | 329 | 9 | 54 | 63 | 70 | 82 | 95 |
| Second study | plain | dense | 329 | 120 | 7 | 16 | 25 | 45 | 79 |
| Second study | agent | BM25 | 267 | 6 | 60 | 71 | 77 | 86 | 96 |
| Second study | agent | dense | 267 | 69 | 20 | 30 | 37 | 54 | 84 |
| 2WikiMultiHopQA | BM25 | BM25 | 389 | 379 | 0 | 6 | 11 | 22 | 90 |
| 2WikiMultiHopQA | BM25 | dense | 389 | 163 | 16 | 21 | 28 | 44 | 89 |
| 2WikiMultiHopQA | hybrid | BM25 | 362 | 411 | 2 | 4 | 7 | 16 | 89 |
| 2WikiMultiHopQA | hybrid | dense | 362 | 206 | 9 | 14 | 20 | 37 | 88 |
| MuSiQue | BM25 | BM25 | 89 | 173 | 0 | 13 | 22 | 46 | 83 |
| MuSiQue | BM25 | dense | 89 | 27 | 30 | 45 | 52 | 66 | 97 |
| MuSiQue | hybrid | BM25 | 69 | 400 | 6 | 7 | 13 | 32 | 80 |
| MuSiQue | hybrid | dense | 69 | 99 | 17 | 25 | 32 | 52 | 96 |

## 9. Added passage is a missing gold article, by the margin of the gap check (pair score minus best pair held)

| collection | start | 0-0.1 | 0.1-0.2 | 0.2-0.3 | 0.3-0.4 | over 0.4 |
|---|---|---|---|---|---|---|
| First study | plain, held out | 10.3 (243) | 22.9 (170) | 38.5 (96) | 40.6 (69) | 50.6 (482) |
| First study | agent, held out | 14.3 (223) | 34.6 (185) | 49.3 (73) | 67.3 (55) | 50.5 (527) |
| First study | plain, explored | 10.8 (212) | 20.4 (162) | 42.9 (84) | 30.6 (72) | 50.4 (496) |
| First study | agent, explored | 16.2 (235) | 28.5 (193) | 55.7 (79) | 45.3 (53) | 59.1 (531) |
| Second study | plain | 18.8 (96) | 36.8 (95) | 47.6 (63) | 28.8 (66) | 56.8 (400) |
| Second study | agent | 13.0 (100) | 27.7 (83) | 47.1 (51) | 40.0 (60) | 50.0 (366) |
| 2WikiMultiHopQA | BM25 | 59.2 (98) | 59.3 (81) | 51.4 (74) | 53.7 (54) | 69.7 (310) |
| 2WikiMultiHopQA | hybrid | 57.1 (84) | 49.3 (73) | 38.7 (62) | 42.3 (52) | 70.7 (328) |
| MuSiQue | BM25 | 4.5 (132) | 10.9 (138) | 14.0 (57) | 10.2 (49) | 13.3 (412) |
| MuSiQue | hybrid | 4.1 (169) | 5.1 (158) | 10.0 (70) | 13.3 (60) | 14.4 (271) |

## 10. The limit of 60 for following links backwards, exploration half of the first study

| limit | complete evidence after PairRepair, plain RAG | best agent | candidates, median, plain RAG | best agent |
|---|---|---|---|---|
| 0 | 86.5 | 82.0 | 30 | 24 |
| 10 | 88.4 | 85.8 | 40 | 30 |
| 30 | 88.6 | 86.2 | 49 | 33 |
| 60 | 88.7 | 86.2 | 53 | 35 |
| 120 | 88.6 | 86.3 | 55 | 36 |
| none | 88.6 | 86.2 | 59 | 37 |

## 11. Cost of the second study's systems, from its released logs (gpt-4o-mini, 1,000 questions)

| system | model calls | input tokens | output tokens | seconds, median | EM | F1 |
|---|---|---|---|---|---|---|
| plain RAG, 5 passages | 1.0 | 531 | 5 | 0.7 | 36.9 | 46.9 |
| two fixed searches (their best system) | 2.0 | 1367 | 12 | 1.5 | 45.2 | 58.2 |
| agent without decomposition | 4.1 | 2631 | 220 | 5.4 | 44.3 | 56.6 |
| full agent | 5.1 | 3349 | 272 | 8.0 | 42.3 | 54.3 |
