# LEAKAGE AUDIT (no model calls)

## 1. Pool leakage, all 759 eligible 3-hop questions

| hop | clean answer named in another paragraph | named in the next hop's paragraph | still in the edited paragraph's title |
|---|---|---|---|
| 1 | 0.94 | 0.75 | 0.06 |
| 2 | 0.91 | 0.88 | 0.05 |
| 3 | 0.06 | - | 0.09 |

## 2. Why single hop faults were absorbed

### Stage C, fresh mode (needs a stage_c.py rerun after the leakage kit; cached)

| hop | absorbed | edited paragraph never read | clean answer in another read paragraph | neither |
|---|---|---|---|---|
| 1 | 33 | 5 | 24 | 4 |
| 2 | 32 | 12 | 18 | 2 |
| 3 | 5 | 0 | 0 | 5 |

### C1, legacy warm mode (pilot evidence)

| hop | absorbed | edited paragraph never read | clean answer in another read paragraph | neither |
|---|---|---|---|---|
| 1 | 34 | 5 | 26 | 3 |
| 2 | 32 | 12 | 18 | 2 |
| 3 | 5 | 0 | 0 | 5 |

## 3. Stage D independence and swap types

| file | questions | distinct final-hop facts | swap kind differs from the answer kind |
|---|---|---|---|
| stage_d_enum_qwen2.5_7b__fresh.jsonl | 40 | 28 | 15/40 |
| stage_d_enum_qwen2.5_7b__fresh_h1_c3.jsonl | 30 | 25 | 5/30 |
| stage_d_enum_qwen2.5_7b__fresh_h2_c3.jsonl | 7 | 5 | 2/7 |
