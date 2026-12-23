# C1 v2 PROPAGATION PROBE (notes agent, MuSiQue-Ans dev 3-hop)

model qwen2.5:7b | dataset sha256 15fa63794d18a94c | notes agent v2 | seed 0

funnel: {"dev_questions": 2417, "eligible_3hop_verbatim": 759, "clean_wrong": 55, "closed_book_correct": 7, "usable": 18}

| single fault | n | applied | failed | absorbed |
|---|---|---|---|---|
| hop 1 | 18 | 8 | 4 | 14 |
| hop 2 | 18 | 15 | 8 | 10 |
| hop 3 | 18 | 17 | 13 | 5 |

| config | n | failed | absorbed | regimes among failed |
|---|---|---|---|---|
| hops 1 | 18 | 4 | 14 | {'unique_singleton': 4} |
| hops 2 | 18 | 8 | 10 | {'unique_singleton': 8} |
| hops 3 | 18 | 13 | 5 | {'unique_singleton': 13} |
| hops 1+2 | 18 | 10 | 8 | {'unique_singleton': 9, 'unique_joint': 1} |
| hops 1+3 | 18 | 14 | 4 | {'unique_singleton': 9, 'unique_joint': 4, 'multiple': 1} |
| hops 2+3 | 18 | 17 | 1 | {'unique_singleton': 7, 'multiple': 3, 'unique_joint': 7} |
| hops 1+2+3 | 18 | 15 | 3 | {'unique_singleton': 5, 'unique_joint': 8, 'multiple': 2} |

pooled FAILED k>=2 bundles: 56  regimes {'unique_singleton': 30, 'unique_joint': 20, 'multiple': 6}  structure rate 0.464
checks {'structure': True, 'enough_failed': True, 'applied': False}

**GATE DECISION: NOT-OK**   (v1 paragraph agent reference: pooled structure rate ~0.07)
