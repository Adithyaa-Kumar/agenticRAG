# STAGE E-TAU REPORT (offline; aggregation rule of the agent over redundant copies)

source stage_d_enum_qwen2.5_7b__fresh.jsonl | questions 40 | single model, single dataset, agent v1, hop-3 copies, LLM-made mirrors (disclosed) | descriptive, no gate

## k=3: failed bundles n=37

tau distribution (smallest repairing set size): {1: 35, 2: 1, 3: 1}
number of minimal sets: {1: 10, 2: 12, 3: 15}

| class | share [95% CI] | LOO exact within class |
|---|---|---|
| any_clean | 0.38 [0.22,0.54] | 14/14 |
| some_singletons | 0.57 [0.41,0.73] | 20/21 |
| joint | 0.05 [0.00,0.14] | 0/2 |

whole table is a symmetric count-threshold function: 0.41 [0.24,0.57]

share of bundles in which copy j repairs alone (j=0 original paragraph, j>=1 mirrors): c0 0.76, c1 0.68, c2 0.57
P(copy repairs alone | it was read in the all-corrupt run) = 0.72 (n=103); | not read = 0.00 (n=8)
copies read in the all-corrupt run: {1: 2, 2: 4, 3: 31}

## k=2: failed bundles n=16

tau distribution (smallest repairing set size): {1: 14, 2: 2}
number of minimal sets: {1: 10, 2: 6}

| class | share [95% CI] | LOO exact within class |
|---|---|---|
| any_clean | 0.38 [0.12,0.62] | 6/6 |
| some_singletons | 0.50 [0.25,0.75] | 8/8 |
| joint | 0.12 [0.00,0.31] | 0/2 |

whole table is a symmetric count-threshold function: 0.50 [0.25,0.75]

share of bundles in which copy j repairs alone (j=0 original paragraph, j>=1 mirrors): c0 0.56, c1 0.69
P(copy repairs alone | it was read in the all-corrupt run) = 0.69 (n=29); | not read = 0.00 (n=3)
copies read in the all-corrupt run: {1: 3, 2: 13}
