# STAGE D REPORT (redundant persistent corruption of the decisive hop; fresh mode; agent v1)

model qwen2.5:7b | sha256 15fa63794d18a94c | funnel {"eligible": 759, "clean_wrong": 113, "valid": 40, "closed_book_correct": 15, "clean_with_mirrors_wrong": 3, "mirror_length": 6, "mirror_nli": 1}

valid questions (mirrors valid, clean run correct): 40

| k copies corruptible | n | failed | absorbed | base_fail | regimes among failed |
|---|---|---|---|---|---|
| 1 | 40 | 5 | 35 | 0 | {'unique_singleton': 5} |
| 2 | 40 | 16 | 24 | 0 | {'unique_joint': 2, 'unique_singleton': 8, 'multiple': 6} |
| 3 | 40 | 37 | 3 | 0 | {'multiple': 27, 'unique_singleton': 9, 'unique_joint': 1} |

failed bundles with k>=2: 53
non-trivial share (minimal family != 'restore exactly the corrupted copies the agent read'): 0.849
structural floor (exact family match, failed k>=2 bundles): all_copies 0.06, first_copy 0.13, last_copy 0.09, all_singletons 0.38, read_set 0.15

gates: D1_questions=PASS  D2_failed_k2plus=PASS  D3_nontrivial=PASS  D4_floor=PASS

**DECISION: STAGE-D-PASS**   (D1 >= 30 questions, D2 >= 20 failed k>=2 bundles, D3 >= 0.30, D4 best floor <= 0.60; thresholds fixed in docs/STAGE_CD_SPEC.md)
