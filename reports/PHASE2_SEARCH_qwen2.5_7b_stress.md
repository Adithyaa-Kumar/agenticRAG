# PHASE 2 SEARCH (spec v1)

Failed bundles only; clusters = fault units sharing a specialist slice; bootstrap = query-level, 10,000 resamples, 95% intervals.

Bundles by tier (non-monotone / monotone): D0: 0/63; D1: 0/55; D2: 5/59; D3: 23/16

## exact (all failed bundles)

| method | D0 | D1 | D2 | D3 |
|---|---|---|---|---|
| loo_restore | 1.00 [1.00,1.00] | 0.87 [0.78,0.95] | 0.56 [0.44,0.69] | 0.46 [0.31,0.62] |
| shapley_b10 | 1.00 [1.00,1.00] | 0.51 [0.38,0.64] | 0.16 [0.08,0.25] | 0.00 [0.00,0.00] |
| loo_pairs | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.95 [0.89,1.00] | 0.90 [0.79,0.97] |
| levelwise | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| ddmin_one | 1.00 [1.00,1.00] | 0.51 [0.38,0.64] | 0.16 [0.08,0.25] | 0.00 [0.00,0.00] |
| ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.85 [0.72,0.95] |
| random_cluster_ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.79 [0.67,0.92] |
| cluster_ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.72 [0.56,0.85] |

## recall (all failed bundles)

| method | D0 | D1 | D2 | D3 |
|---|---|---|---|---|
| loo_restore | 1.00 [1.00,1.00] | 0.87 [0.78,0.95] | 0.64 [0.53,0.74] | 0.55 [0.41,0.69] |
| shapley_b10 | 1.00 [1.00,1.00] | 0.75 [0.69,0.82] | 0.48 [0.42,0.55] | 0.20 [0.16,0.24] |
| loo_pairs | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.95 [0.89,1.00] | 0.95 [0.88,0.99] |
| levelwise | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| ddmin_one | 1.00 [1.00,1.00] | 0.75 [0.69,0.82] | 0.52 [0.46,0.57] | 0.22 [0.19,0.26] |
| ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.95 [0.91,0.99] |
| random_cluster_ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.94 [0.90,0.98] |
| cluster_ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.90 [0.85,0.95] |

## valid (all failed bundles)

| method | D0 | D1 | D2 | D3 |
|---|---|---|---|---|
| loo_restore | 1.00 [1.00,1.00] | 0.87 [0.78,0.95] | 0.72 [0.61,0.83] | 0.69 [0.54,0.82] |
| shapley_b10 | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| loo_pairs | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.95 [0.89,1.00] | 0.97 [0.92,1.00] |
| levelwise | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| ddmin_one | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| random_cluster_ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| cluster_ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |

## exact on monotone bundles only

| method | D0 | D1 | D2 | D3 |
|---|---|---|---|---|
| loo_restore | 1.00 [1.00,1.00] | 0.87 [0.78,0.95] | 0.58 [0.46,0.69] | 0.56 [0.31,0.81] |
| shapley_b10 | 1.00 [1.00,1.00] | 0.51 [0.38,0.64] | 0.17 [0.08,0.27] | 0.00 [0.00,0.00] |
| loo_pairs | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.95 [0.88,1.00] | 1.00 [1.00,1.00] |
| levelwise | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| ddmin_one | 1.00 [1.00,1.00] | 0.51 [0.38,0.64] | 0.17 [0.08,0.27] | 0.00 [0.00,0.00] |
| ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| random_cluster_ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
| cluster_ddmin_enum | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |

## exact on NON-monotone bundles (diagnostic)

| method | D0 | D1 | D2 | D3 |
|---|---|---|---|---|
| loo_restore | n/a n=0 | n/a n=0 | 0.40 [0.00,0.80] n=5 | 0.39 [0.22,0.61] n=23 |
| shapley_b10 | n/a n=0 | n/a n=0 | 0.00 [0.00,0.00] n=5 | 0.00 [0.00,0.00] n=23 |
| loo_pairs | n/a n=0 | n/a n=0 | 1.00 [1.00,1.00] n=5 | 0.83 [0.65,0.96] n=23 |
| levelwise | n/a n=0 | n/a n=0 | 1.00 [1.00,1.00] n=5 | 1.00 [1.00,1.00] n=23 |
| ddmin_one | n/a n=0 | n/a n=0 | 0.00 [0.00,0.00] n=5 | 0.00 [0.00,0.00] n=23 |
| ddmin_enum | n/a n=0 | n/a n=0 | 1.00 [1.00,1.00] n=5 | 0.74 [0.57,0.91] n=23 |
| random_cluster_ddmin_enum | n/a n=0 | n/a n=0 | 1.00 [1.00,1.00] n=5 | 0.65 [0.43,0.83] n=23 |
| cluster_ddmin_enum | n/a n=0 | n/a n=0 | 1.00 [1.00,1.00] n=5 | 0.52 [0.30,0.74] n=23 |

## pipeline calls per bundle (mean)

| method | D0 | D1 | D2 | D3 |
|---|---|---|---|---|
| loo_restore | 1.00 | 2.00 | 3.00 | 6.00 |
| shapley_b10 | 2.00 | 4.00 | 7.91 | 35.23 |
| loo_pairs | 1.00 | 2.13 | 4.05 | 12.92 |
| levelwise | 1.00 | 2.13 | 4.09 | 16.10 |
| ddmin_one | 1.00 | 2.38 | 3.27 | 6.38 |
| ddmin_enum | 2.00 | 3.49 | 6.03 | 21.08 |
| random_cluster_ddmin_enum | 2.00 | 3.49 | 5.86 | 19.82 |
| cluster_ddmin_enum | 2.00 | 3.49 | 5.83 | 20.15 |
| brute_force | 2.00 | 4.00 | 8.00 | 64.00 |

## Pre-registered checks (spec section 5)

- H4 cluster_ddmin_enum exact on monotone D2 = 1.00 [1.00,1.00] (need >= 0.90): **PASS**
- H4 cluster_ddmin_enum exact on monotone D3 = 1.00 [1.00,1.00] (need >= 0.90): **PASS**
- H4b exact(cluster_ddmin_enum) - exact(loo_restore) at D3 = 0.26 [0.05,0.46] (need lower bound > 0): **PASS**
- H5a mean calls at D3 = 20.15 (need <= 32 = half of brute force): **PASS**
- H5b calls(cluster_ddmin_enum) - calls(shapley_b10) at D3 = -15.08 [-18.05,-12.00] (need upper bound < 0): **PASS**
- H5b calls(cluster_ddmin_enum) - calls(levelwise) at D3 = 4.05 [1.41,6.41] (need upper bound < 0): **FAIL**
- H6 calls(cluster_ddmin_enum) - calls(ddmin_enum), D2+D3 pooled = -0.48 [-0.93,-0.05] (need upper bound < 0, else the cluster claim is dropped): **PASS**
- H6 calls(cluster_ddmin_enum) - calls(random_cluster_ddmin_enum), D2+D3 pooled = 0.11 [-0.25,0.48] (need upper bound < 0, else the cluster claim is dropped): **FAIL**
