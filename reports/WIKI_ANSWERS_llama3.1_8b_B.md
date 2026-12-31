# Answers with evidence repaired from 5,233,329 Wikipedia introductions

llama3.1:8b, the paper's agent prompt, answer first. Method frozen.

| start | questions | repaired | complete evidence | EM | F1 | EM gain | F1 gain |
|---|---|---|---|---|---|---|---|
| B. BM25 over all of Wikipedia | 1000 | 71.2% | 38.3 -> 57.4 | 41.1 -> 46.8 | 50.3 -> 55.9 | +5.7 [4.1, 7.4] | +5.6 [4.1, 7.2] |

**B. BM25 over all of Wikipedia: PASS**   EM +5.7 [4.1, 7.4] (needs at least +2.0, interval above 0)
**C. PAIR SCORING MATTERS AT SCALE: PASS**   part B, best pair minus best single passage +9.9 [7.4, 12.3] (needs the interval above 0)

### Where the gain comes from

| start | group | questions | EM before | EM after |
|---|---|---|---|---|
| B. BM25 over all of Wikipedia | repair completed the evidence | 196 | 32.7 | 58.7 |
| B. BM25 over all of Wikipedia | repaired, still incomplete | 371 | 20.5 | 22.9 |
| B. BM25 over all of Wikipedia | repaired although already complete | 145 | 54.5 | 52.4 |

### Ablation at full scale, complete evidence (all picked cases, no model)

| start | cases | before | PairRepair | no gap check (best pair, always) | best single linked passage, always | next BM25 passage, always | pair minus single | gap check minus none |
|---|---|---|---|---|---|---|---|---|
| B. BM25 over all of Wikipedia | 1000 | 38.3 | 57.4 | 57.5 | 47.6 | 38.0 | +9.9 [7.4, 12.3] | -0.1 [-0.7, 0.5] |

left out, original prompt too long: 0; repairs that did not fit: 0; unfinished answers: 12
Rules: reports/WIKI_ANSWER_RULES.md
