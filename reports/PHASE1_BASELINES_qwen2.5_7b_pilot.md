# PHASE 1 BASELINES (spec v1)

Scored on bundles with status `failed`; bootstrap = query-level, 10,000 resamples, 95% percentile intervals.

Status counts: D0: absorbed=3, failed=63; D1: absorbed=4, base_fail=7, failed=55; D2: absorbed=2, failed=64

## exact

| method | D0 | D1 | D2 |
|---|---|---|---|
| loo_restore | 1.00 [1.00,1.00] | 0.87 [0.78,0.95] | 0.56 [0.44,0.69] |
| shapley_b10 | 1.00 [1.00,1.00] | 0.51 [0.38,0.64] | 0.16 [0.08,0.25] |
| llm_judge | 0.38 [0.27,0.49] | 0.09 [0.02,0.18] | 0.02 [0.00,0.05] |
| predict_all | 1.00 [1.00,1.00] | 0.13 [0.05,0.22] | 0.05 [0.00,0.11] |
| random_single | 1.00 [1.00,1.00] | 0.22 [0.11,0.33] | 0.05 [0.00,0.11] |

## f1

| method | D0 | D1 | D2 |
|---|---|---|---|
| loo_restore | 1.00 [1.00,1.00] | 0.87 [0.78,0.95] | 0.67 [0.56,0.77] |
| shapley_b10 | 1.00 [1.00,1.00] | 0.84 [0.79,0.88] | 0.61 [0.56,0.67] |
| llm_judge | 0.38 [0.27,0.49] | 0.09 [0.02,0.18] | 0.05 [0.01,0.10] |
| predict_all | 1.00 [1.00,1.00] | 0.13 [0.05,0.22] | 0.05 [0.00,0.11] |
| random_single | 1.00 [1.00,1.00] | 0.55 [0.45,0.64] | 0.33 [0.26,0.41] |

## unit_f1

| method | D0 | D1 | D2 |
|---|---|---|---|
| loo_restore | 1.00 [1.00,1.00] | 0.87 [0.78,0.95] | 0.64 [0.53,0.74] |
| shapley_b10 | 1.00 [1.00,1.00] | 0.84 [0.79,0.88] | 0.68 [0.64,0.73] |
| llm_judge | 0.49 [0.38,0.61] | 0.69 [0.59,0.78] | 0.72 [0.64,0.80] |
| predict_all | 1.00 [1.00,1.00] | 0.87 [0.83,0.92] | 0.92 [0.89,0.95] |
| random_single | 1.00 [1.00,1.00] | 0.63 [0.55,0.71] | 0.51 [0.46,0.55] |

## valid

| method | D0 | D1 | D2 |
|---|---|---|---|
| loo_restore | 1.00 [1.00,1.00] | 0.87 [0.78,0.95] | 0.72 [0.61,0.83] |
| shapley_b10 | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| llm_judge | 0.56 [0.43,0.68] | 0.80 [0.69,0.91] | 0.83 [0.73,0.92] |
| predict_all | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| random_single | 1.00 [1.00,1.00] | 0.71 [0.58,0.82] | 0.55 [0.42,0.67] |

## min_card_hit

| method | D0 | D1 | D2 |
|---|---|---|---|
| loo_restore | 1.00 [1.00,1.00] | 0.87 [0.78,0.95] | 0.72 [0.61,0.83] |
| shapley_b10 | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.94 [0.88,0.98] |
| llm_judge | 0.38 [0.27,0.49] | 0.09 [0.02,0.18] | 0.05 [0.00,0.11] |
| predict_all | 1.00 [1.00,1.00] | 0.13 [0.05,0.22] | 0.05 [0.00,0.11] |
| random_single | 1.00 [1.00,1.00] | 0.71 [0.58,0.82] | 0.55 [0.42,0.67] |

## pipeline calls per bundle (mean) vs brute force over fault units

| method | D0 | D1 | D2 |
|---|---|---|---|
| loo_restore | 1.00 | 2.00 | 3.00 |
| shapley_b10 | 2.00 | 4.00 | 7.91 |
| llm_judge | 0.00 | 0.00 | 0.00 |
| predict_all | 1.00 | 1.00 | 1.00 |
| random_single | 1.00 | 1.00 | 1.00 |
| brute_force | 2.00 | 4.00 | 8.00 |

## exact match by regime (D1+D2 pooled)

| method | unique_singleton | unique_joint | multiple |
|---|---|---|---|
| loo_restore | 1.00 (n=24) | 0.00 (n=14) | 0.74 (n=81) |
| shapley_b10 | 1.00 (n=24) | 1.00 (n=14) | 0.00 (n=81) |
| llm_judge | 0.00 (n=24) | 0.43 (n=14) | 0.00 (n=81) |
| predict_all | 0.00 (n=24) | 0.71 (n=14) | 0.00 (n=81) |
| random_single | 0.62 (n=24) | 0.00 (n=14) | 0.00 (n=81) |

## Pre-registered checks (spec section 6)

- H1 LOO exact D0 - D2 = 0.45 [0.32,0.58] (need >= 0.30, lower bound > 0): **PASS**
- H2 D2 exact of non-LOO baselines: shapley_b10=0.16, llm_judge=0.02 (need one < 0.50; none >= 0.90): **PASS**
- H3 max brute-force cost over fault units = 8 calls (need >= 16 for an efficiency claim): **NOT YET (needs the D3 tier)**
- cells >= 20 failed bundles per tier: **PASS**
- label stability >= 0.85 on >= 40 bundles: stability=0.85 on n=20: **NOT MET**
