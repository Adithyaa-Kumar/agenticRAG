# PairRepair and the title-anchored walk of arXiv 2612.36692 (evidence only)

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

## MuSiQue, 1000 questions

**REBUILT METHOD: VALID**   Recall@5 dense 49.7, walk 56.0, gain +6.3 [4.7, 7.9] (needs at least +3.0)

| evidence | complete evidence | against hybrid search |
|---|---|---|
| hybrid search | 26.7 |  |
| hybrid search + PairRepair | 30.6 | +3.9 [2.5, 5.4] |
| Title Anchors walk | 37.4 | +10.7 [7.4, 14.0] |
| Title Anchors walk + PairRepair | 39.1 | +12.4 [9.2, 15.7] |

PairRepair on the walk: +1.7 [0.6, 2.8]; hybrid + PairRepair minus walk: -6.8 [-10.0, -3.6]

Rules: reports/TITLE_ANCHOR_RULES.md
