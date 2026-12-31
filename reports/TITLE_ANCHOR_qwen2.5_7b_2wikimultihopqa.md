# PairRepair and the title-anchored walk of arXiv 2612.36692 (qwen2.5:7b)

Top 10 passages in every arm, same encoder, same questions.

## 2WikiMultiHopQA, 1000 questions

**REBUILT METHOD: VALID**   Recall@5 dense 72.2, walk 87.7, gain +15.5 [14.0, 17.0] (needs at least +10.0)

| evidence | complete evidence | against hybrid search |
|---|---|---|
| hybrid search | 46.7 |  |
| hybrid search + PairRepair | 68.4 | +21.7 [19.2, 24.3] |
| Title Anchors walk | 79.4 | +32.7 [29.6, 35.8] |
| Title Anchors walk + PairRepair | 88.9 | +42.2 [39.0, 45.4] |

PairRepair on the walk: +9.5 [7.7, 11.4]; hybrid + PairRepair minus walk: -11.0 [-14.1, -7.9]

| evidence | EM | F1 | EM against hybrid search (847 questions) |
|---|---|---|---|
| hybrid search | 28.8 | 34.0 |  |
| hybrid search + PairRepair | 34.8 | 41.6 | +6.0 [4.1, 8.0] |
| Title Anchors walk | 33.3 | 40.2 | +4.5 [1.7, 7.3] |
| Title Anchors walk + PairRepair | 34.6 | 41.6 | +5.8 [3.0, 8.7] |

**T1. PAIRREPAIR IMPROVES THE WALK: FAIL**   EM +1.3 [0.2, 2.5] (needs at least +2.0, interval above 0)
**T2. HYBRID SEARCH + PAIRREPAIR AGAINST THE WALK: NO DIFFERENCE SHOWN**   EM +1.5 [-1.2, 4.3]

Rules: reports/TITLE_ANCHOR_RULES.md
