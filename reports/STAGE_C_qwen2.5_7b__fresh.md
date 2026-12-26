# STAGE C REPORT (fresh mode; single fault; MuSiQue 3-hop; agent v1)

model qwen2.5:7b | sha256 15fa63794d18a94c | funnel {"eligible": 759, "clean_wrong": 99, "usable": 41, "closed_book_correct": 10}

recovery (absorbed share): hop 1: 33/41 = 0.80  hop 2: 32/41 = 0.78  hop 3: 5/41 = 0.12   [AgenticRAG-FP pooled recovery 0.71 / 0.70 / 0.27, different model and corruption site]

exact-hop accuracy among FAILED cases (Wilson 95%). *b2 = earliest-first two-probe budget never tests hop 3 (censored, not zero).

| method | hop 1 (n=8) | hop 2 (n=9) | hop 3 (n=36) |
|---|---|---|---|
| coverage | 0.88 [0.53,0.98] | 0.00 [0.00,0.30] | 0.03 [0.00,0.14] |
| judge_aao | 0.00 [0.00,0.32] | 0.33 [0.12,0.65] | 0.53 [0.37,0.68] |
| judge_sbs | 0.25 [0.07,0.59] | 0.44 [0.19,0.73] | 0.06 [0.02,0.18] |
| judge_bin | 0.00 [0.00,0.32] | 0.11 [0.02,0.44] | 0.83 [0.68,0.92] |
| probe_frozen_b3 | 0.12 [0.02,0.47] | 0.22 [0.06,0.55] | 0.97 [0.86,1.00] |
| probe_frozen_b2 | 0.12 [0.02,0.47] | 0.22 [0.06,0.55] | 0.00 [0.00,0.10] |
| probe_regen_b3 | 1.00 [0.68,1.00] | 1.00 [0.70,1.00] | 1.00 [0.90,1.00] |
| probe_regen_b2 | 1.00 [0.68,1.00] | 1.00 [0.70,1.00] | 0.00 [0.00,0.10] |

C1 coverage hop-1 >= 0.80 and hops 2,3 <= 0.20 : PASS
C2 >= 20 failed cases at hop 3 : PASS
C3 all judge variants < 0.60 at hops 2 and 3 : MISS

Misses are reported, not tuned. probe_regen is 1.00 BY CONSTRUCTION, not a result: with a single fault, restoring the injected hop reproduces the clean run, which every usable question already passed.
