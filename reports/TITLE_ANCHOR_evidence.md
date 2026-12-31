# PairRepair and the title-anchored walk of arXiv 2612.36692 (evidence only)

Top 10 passages in every arm, same encoder, same questions. Where the prompt would be too long, the last passages are dropped.

## 2WikiMultiHopQA, 1000 questions

**REBUILT METHOD: VALID**   Recall@5 dense 72.2, walk 92.2, gain +20.1 [18.5, 21.6] (needs at least +10.0); names that are a title: 2835, paper 2878 (needs to be within 5%)

| evidence | complete evidence | against hybrid search |
|---|---|---|
| hybrid search | 46.7 |  |
| hybrid search + PairRepair | 68.2 | +21.5 [19.0, 24.0] |
| Title Anchors walk | 94.1 | +47.4 [44.2, 50.6] |
| Title Anchors walk + PairRepair | 95.3 | +48.6 [45.4, 51.8] |

PairRepair on the walk: +1.2 [0.5, 2.0]; hybrid + PairRepair minus walk: -25.9 [-28.9, -22.9]
lists shortened to fit: 152; repairs that did not fit: 9 (of 2000)

## MuSiQue, 1000 questions

**REBUILT METHOD: VALID**   Recall@5 dense 49.7, walk 56.2, gain +6.5 [4.9, 8.2] (needs at least +3.0); names that are a title: 4102, paper 4100 (needs to be within 5%)

| evidence | complete evidence | against hybrid search |
|---|---|---|
| hybrid search | 26.7 |  |
| hybrid search + PairRepair | 30.6 | +3.9 [2.5, 5.4] |
| Title Anchors walk | 38.0 | +11.3 [8.0, 14.6] |
| Title Anchors walk + PairRepair | 39.7 | +13.0 [9.8, 16.3] |

PairRepair on the walk: +1.7 [0.6, 2.8]; hybrid + PairRepair minus walk: -7.4 [-10.6, -4.2]
lists shortened to fit: 0; repairs that did not fit: 0 (of 2000)

Rules: reports/TITLE_ANCHOR_RULES.md
