# STAGE D REPORT (redundant persistent corruption of hop 1, 3 copies; fresh mode; agent v1)

model qwen2.5:7b | sha256 15fa63794d18a94c | funnel {"eligible": 759, "clean_wrong": 92, "valid": 30, "closed_book_correct": 9, "clean_with_mirrors_wrong": 7, "mirror_answer_lost": 1}

valid questions (mirrors valid, clean run correct): 30

| k copies corruptible | n | failed | absorbed | base_fail | regimes among failed |
|---|---|---|---|---|---|
| 1 | 30 | 3 | 27 | 0 | {'unique_singleton': 3} |
| 2 | 30 | 4 | 26 | 0 | {'unique_singleton': 4} |
| 3 | 30 | 9 | 21 | 0 | {'multiple': 5, 'unique_singleton': 3, 'unique_joint': 1} |

failed bundles with k>=2: 13
non-trivial share (minimal family != 'restore exactly the corrupted copies the agent read'): 1.000
structural floor (exact family match, failed k>=2 bundles): all_copies 0.00, first_copy 0.08, last_copy 0.38, all_singletons 0.15, read_set 0.00

gates: D1_questions=PASS  D2_failed_k2plus=FAIL  D3_nontrivial=PASS  D4_floor=PASS

**DECISION: STAGE-D-FAIL**   (D1 >= 30 questions, D2 >= 20 failed k>=2 bundles, D3 >= 0.30, D4 best floor <= 0.60; thresholds fixed in docs/STAGE_CD_SPEC.md)

timing: 5634 s for 139 tried / 30 valid = 188 s per valid question; projected 2.1 h for 40 valid questions (cache hits make a rerun cheaper); failed k=3 bundles 9 of 30 valid
