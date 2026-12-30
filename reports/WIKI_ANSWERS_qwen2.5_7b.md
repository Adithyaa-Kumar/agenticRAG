# Answers with evidence repaired from 5,233,329 Wikipedia introductions

qwen2.5:7b, the paper's agent prompt, answer first. Method frozen.

| start | questions | repaired | complete evidence | EM | F1 | EM gain | F1 gain |
|---|---|---|---|---|---|---|---|
| B. BM25 over all of Wikipedia | 1000 | 71.2% | 38.3 -> 57.4 | 44.4 -> 52.6 | 52.0 -> 60.5 | +8.2 [6.3, 10.1] | +8.5 [6.6, 10.4] |
| A. paper's plain RAG | 2500 | 57.1% | 74.7 -> 83.7 | 57.7 -> 61.3 | 65.4 -> 69.1 | +3.6 [2.6, 4.5] | +3.7 [2.8, 4.6] |
| A. paper's best agent | 2497 | 58.5% | 68.5 -> 78.9 | 56.2 -> 60.0 | 63.7 -> 67.8 | +3.8 [3.0, 4.8] | +4.0 [3.2, 4.9] |

**B. BM25 over all of Wikipedia: PASS**   EM +8.2 [6.3, 10.1] (needs at least +2.0, interval above 0)
**A. paper's plain RAG: PASS**   EM +3.6 [2.6, 4.5] (needs at least +2.0, interval above 0)
**A. paper's best agent: PASS**   EM +3.8 [3.0, 4.8] (needs at least +2.0, interval above 0)
**C. PAIR SCORING MATTERS AT SCALE: PASS**   part B, best pair minus best single passage +9.9 [7.4, 12.3] (needs the interval above 0)

### Where the gain comes from

| start | group | questions | EM before | EM after |
|---|---|---|---|---|
| B. BM25 over all of Wikipedia | repair completed the evidence | 196 | 29.1 | 67.9 |
| B. BM25 over all of Wikipedia | repaired, still incomplete | 371 | 21.3 | 23.7 |
| B. BM25 over all of Wikipedia | repaired although already complete | 145 | 73.1 | 71.0 |
| A. paper's plain RAG | repair completed the evidence | 232 | 27.6 | 65.9 |
| A. paper's plain RAG | repaired, still incomplete | 369 | 17.9 | 18.4 |
| A. paper's plain RAG | repaired although already complete | 826 | 64.5 | 64.3 |
| A. paper's best agent | repair completed the evidence | 263 | 30.4 | 67.3 |
| A. paper's best agent | repaired, still incomplete | 468 | 27.1 | 28.0 |
| A. paper's best agent | repaired although already complete | 730 | 63.8 | 63.2 |

### Ablation at full scale, complete evidence (all picked cases, no model)

| start | cases | before | PairRepair | no gap check (best pair, always) | best single linked passage, always | next BM25 passage, always | pair minus single | gap check minus none |
|---|---|---|---|---|---|---|---|---|
| B. BM25 over all of Wikipedia | 1000 | 38.3 | 57.4 | 57.5 | 47.6 | 38.0 | +9.9 [7.4, 12.3] | -0.1 [-0.7, 0.5] |
| A. paper's plain RAG | 2500 | 74.7 | 83.7 | 83.1 | 77.5 | 74.8 | +5.6 [4.6, 6.5] | +0.6 [0.3, 0.9] |
| A. paper's best agent | 2500 | 68.5 | 78.9 | 79.0 | 73.4 | 71.6 | +5.6 [4.6, 6.7] | -0.1 [-0.4, 0.2] |

left out, original prompt too long: 3; repairs that did not fit: 0; unfinished answers: 6
Rules: reports/WIKI_ANSWER_RULES.md
