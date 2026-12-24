# STAGE D REPORT (redundant persistent corruption of hop 2, 3 copies; fresh mode; agent v1)

model qwen2.5:7b | sha256 15fa63794d18a94c | funnel {"eligible": 759, "clean_wrong": 23, "clean_with_mirrors_wrong": 4, "valid": 7, "closed_book_correct": 4, "no_support_sentence": 2}

valid questions (mirrors valid, clean run correct): 7

| k copies corruptible | n | failed | absorbed | base_fail | regimes among failed |
|---|---|---|---|---|---|
| 1 | 7 | 0 | 7 | 0 | {} |
| 2 | 7 | 0 | 7 | 0 | {} |
| 3 | 7 | 0 | 7 | 0 | {} |

failed bundles with k>=2: 0
non-trivial share (minimal family != 'restore exactly the corrupted copies the agent read'): 0.000
structural floor (exact family match, failed k>=2 bundles): all_copies 0.00, first_copy 0.00, last_copy 0.00, all_singletons 0.00, read_set 0.00

gates: D1_questions=FAIL  D2_failed_k2plus=FAIL  D3_nontrivial=FAIL  D4_floor=FAIL

**DECISION: PILOT-ONLY (the pre-registered gates need >= 30 valid questions)**   (D1 >= 30 questions, D2 >= 20 failed k>=2 bundles, D3 >= 0.30, D4 best floor <= 0.60; thresholds fixed in docs/STAGE_CD_SPEC.md)

timing: 1506 s for 40 tried / 7 valid = 215 s per valid question; projected 2.4 h for 40 valid questions (cache hits make a rerun cheaper); failed k=3 bundles 0 of 7 valid
