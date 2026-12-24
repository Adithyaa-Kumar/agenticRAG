# STAGE E1 REPORT (offline, Stage D tables; spec docs/STAGE_E_SPEC.md)

source results\tables\stage_d_enum_qwen2.5_7b__fresh.jsonl | questions 40 | single model, single dataset, agent v1, LLM-made mirrors (disclosed) | replay residual 0.5%

## k=3 copies corruptible (PRIMARY): failed bundles n=37, unknown states X=6, regimes {'multiple': 27, 'unique_singleton': 9, 'unique_joint': 1}

| method | exact family [95% CI] | mean probes |
|---|---|---|
| all_copies | 0.03 [0.00,0.08] | 0.00 |
| first_copy | 0.11 [0.03,0.22] | 0.00 |
| last_copy | 0.00 [0.00,0.00] | 0.00 |
| all_singletons | 0.38 [0.22,0.54] | 0.00 |
| read_set | 0.08 [0.00,0.19] | 0.00 |
| loo_restore | 0.92 [0.81,1.00] | 3.00 |
| shapley_b10 | 0.27 [0.14,0.41] | 5.86 |
| lv_index | 1.00 [1.00,1.00] | 3.43 |
| lv_reverse | 1.00 [1.00,1.00] | 3.43 |
| lv_read | 1.00 [1.00,1.00] | 3.43 |
| gcjr_all | 0.97 [0.92,1.00] | 3.43 |
| gcjr_slice | 0.97 [0.92,1.00] | 3.14 |
| ddmin_enum | 0.97 [0.92,1.00] | 3.92 |
| mono_index | 0.97 [0.92,1.00] | 3.49 |
| mono_read | 0.89 [0.78,0.97] | 5.16 |
| border lower bound (monotone) | - | 3.22 |

monotone tables 33/37; E1a headroom (X-B)/X = 0.46 [0.40,0.52]; size-3 minimal sets in 0.03 of bundles (GCJR q<=2 cannot return them); read-set-slice covers the true family in 0.97 [0.92,1.00]; true family includes a copy that was NOT read in the all-corrupt run in 0.00
AUC of the budget curve (mean exact accuracy over b=1..5): index 0.681, reverse 0.627, read 0.708; paired read-index 0.03 [0.01,0.05]; monotone-adaptive read-index -0.37 [-0.48,-0.26]

## k=2 copies corruptible (secondary): failed bundles n=16, unknown states X=2, regimes {'unique_joint': 2, 'unique_singleton': 8, 'multiple': 6}

| method | exact family [95% CI] | mean probes |
|---|---|---|
| all_copies | 0.12 [0.00,0.31] | 0.00 |
| first_copy | 0.19 [0.00,0.38] | 0.00 |
| last_copy | 0.31 [0.12,0.56] | 0.00 |
| all_singletons | 0.38 [0.12,0.62] | 0.00 |
| read_set | 0.31 [0.12,0.56] | 0.00 |
| loo_restore | 0.88 [0.69,1.00] | 2.00 |
| shapley_b10 | 0.62 [0.38,0.88] | 2.00 |
| lv_index | 1.00 [1.00,1.00] | 2.00 |
| lv_reverse | 1.00 [1.00,1.00] | 2.00 |
| lv_read | 1.00 [1.00,1.00] | 2.00 |
| gcjr_all | 1.00 [1.00,1.00] | 2.00 |
| gcjr_slice | 1.00 [1.00,1.00] | 1.81 |
| ddmin_enum | 1.00 [1.00,1.00] | 2.00 |
| mono_index | 1.00 [1.00,1.00] | 2.00 |
| mono_read | 1.00 [1.00,1.00] | 2.00 |
| border lower bound (monotone) | - | 2.00 |

monotone tables 16/16; E1a headroom (X-B)/X = 0.00 [0.00,0.00]; size-3 minimal sets in 0.00 of bundles (GCJR q<=2 cannot return them); read-set-slice covers the true family in 1.00 [1.00,1.00]; true family includes a copy that was NOT read in the all-corrupt run in 0.00
AUC of the budget curve (mean exact accuracy over b=1..1): index 0.312, reverse 0.438, read 0.438; paired read-index 0.12 [0.00,0.31]; monotone-adaptive read-index 0.12 [0.00,0.31]

## gates

- E1a_headroom (mean (X-B)/X >= 0.25 on failed k=3): PASS  (0.46)
- E1b_LOO_collapse (LOO exact <= 0.60 on failed k=3): FAIL  (0.92)
- E1c_slice_coverage (prediction < 0.80; reported either way): NOT SUPPORTED  (0.97)
- E1d_read_guided (AUC CI excludes 0, positive, at k=3 AND k=2): FAIL  (k3 0.03 [0.01,0.05]; k2 0.12 [0.00,0.31])

**DECISION: E1-METHOD-FAIL: headroom exists but read-guided ordering does not help -> no method claim; measurement contribution (RQ1, RQ2, E1b, E1c)**
