# PairRepair and the title-anchored walk of arXiv 2612.36692 (qwen2.5:7b)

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

| evidence | EM | F1 | EM against hybrid search (1000 questions) |
|---|---|---|---|
| hybrid search | 27.8 | 33.7 |  |
| hybrid search + PairRepair | 34.3 | 41.8 | +6.5 [4.7, 8.3] |
| Title Anchors walk | 34.8 | 42.8 | +7.0 [4.4, 9.6] |
| Title Anchors walk + PairRepair | 35.3 | 43.3 | +7.5 [4.9, 10.1] |

**T1. PAIRREPAIR IMPROVES THE WALK: FAIL**   EM +0.5 [-0.1, 1.2] (needs at least +2.0, interval above 0)
**T2. HYBRID SEARCH + PAIRREPAIR AGAINST THE WALK: NO DIFFERENCE SHOWN**   EM -0.5 [-2.9, 1.9]

Rules: reports/TITLE_ANCHOR_RULES.md
