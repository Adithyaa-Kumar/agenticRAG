# STAGE D REPORT (redundant persistent corruption of hop 1, 3 copies; fresh mode; agent v1)

model qwen2.5:7b | sha256 15fa63794d18a94c | funnel {"eligible": 759, "clean_wrong": 23, "valid": 9, "closed_book_correct": 4, "clean_with_mirrors_wrong": 3, "mirror_answer_lost": 1}

valid questions (mirrors valid, clean run correct): 9

| k copies corruptible | n | failed | absorbed | base_fail | regimes among failed |
|---|---|---|---|---|---|
| 1 | 9 | 1 | 8 | 0 | {'unique_singleton': 1} |
| 2 | 9 | 1 | 8 | 0 | {'unique_singleton': 1} |
| 3 | 9 | 4 | 5 | 0 | {'multiple': 3, 'unique_singleton': 1} |

failed bundles with k>=2: 5
non-trivial share (minimal family != 'restore exactly the corrupted copies the agent read'): 1.000
structural floor (exact family match, failed k>=2 bundles): all_copies 0.00, first_copy 0.00, last_copy 0.40, all_singletons 0.20, read_set 0.00

gates: D1_questions=FAIL  D2_failed_k2plus=FAIL  D3_nontrivial=PASS  D4_floor=PASS

**DECISION: PILOT-ONLY (the pre-registered gates need >= 30 valid questions)**   (D1 >= 30 questions, D2 >= 20 failed k>=2 bundles, D3 >= 0.30, D4 best floor <= 0.60; thresholds fixed in docs/STAGE_CD_SPEC.md)

timing: 5938 s for 40 tried / 9 valid = 660 s per valid question; projected 7.3 h for 40 valid questions (cache hits make a rerun cheaper); failed k=3 bundles 4 of 9 valid
