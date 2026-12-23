# STRUCTURAL AUDIT (no model calls)

## c1_enum_qwen2.5_7b.jsonl

exact family match among FAILED bundles (structure-only predictors vs exhaustive truth)

| config | n | last_hop | first_hop | all_faults | all_singletons | leave_one_out (project) |
|---|---|---|---|---|---|---|
| 1 | 6 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| 3 | 35 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| 1+3 | 36 | 0.86 | 0.03 | 0.11 | 0.00 | 0.89 |
| 2+3 | 36 | 0.81 | 0.03 | 0.17 | 0.00 | 0.83 |
| 1+2+3 | 37 | 0.70 | 0.03 | 0.05 | 0.00 | 0.76 |
| 1+2 | 12 | 0.25 | 0.17 | 0.25 | 0.33 | 0.42 |
| 2 | 8 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| POOLED | 170 | 0.81 | 0.32 | 0.38 | 0.31 | 0.85 |
| POOLED k>=2 | 121 | 0.74 | 0.04 | 0.12 | 0.03 | 0.79 |

best structure-only predictor pooled over k>=2 configs (n=121): **last_hop = 0.74**   (leave-one-out reference 0.79)

## c1v2_enum_qwen2.5_7b.jsonl

exact family match among FAILED bundles (structure-only predictors vs exhaustive truth)

| config | n | last_hop | first_hop | all_faults | all_singletons | leave_one_out (project) |
|---|---|---|---|---|---|---|
| 3 | 13 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| 1+3 | 14 | 0.64 | 0.00 | 0.29 | 0.07 | 0.64 |
| 2+3 | 17 | 0.35 | 0.06 | 0.41 | 0.18 | 0.41 |
| 1+2+3 | 15 | 0.27 | 0.00 | 0.00 | 0.00 | 0.40 |
| 1 | 4 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| 1+2 | 10 | 0.70 | 0.20 | 0.10 | 0.00 | 0.90 |
| 2 | 8 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| POOLED | 81 | 0.63 | 0.35 | 0.46 | 0.36 | 0.69 |
| POOLED k>=2 | 56 | 0.46 | 0.05 | 0.21 | 0.07 | 0.55 |

best structure-only predictor pooled over k>=2 configs (n=56): **last_hop = 0.46**   (leave-one-out reference 0.55)
