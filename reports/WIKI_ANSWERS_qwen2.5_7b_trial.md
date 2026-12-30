# Answers with evidence repaired from 5,233,329 Wikipedia introductions

qwen2.5:7b, the paper's agent prompt, answer first. Method frozen.

| start | questions | repaired | complete evidence | EM | F1 | EM gain | F1 gain |
|---|---|---|---|---|---|---|---|
| B. BM25 over all of Wikipedia | 5 | 80.0% | 0.0 -> 40.0 | 0.0 -> 20.0 | 17.8 -> 37.8 | +20.0 [0.0, 60.0] | +20.0 [0.0, 60.0] |
| A. paper's plain RAG | 5 | 20.0% | 80.0 -> 80.0 | 60.0 -> 60.0 | 60.0 -> 60.0 | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] |
| A. paper's best agent | 5 | 20.0% | 60.0 -> 80.0 | 40.0 -> 60.0 | 45.7 -> 65.7 | +20.0 [0.0, 60.0] | +20.0 [0.0, 60.0] |

**B. BM25 over all of Wikipedia: TRIAL SIZE, NOT A RESULT: FAIL**   EM +20.0 [0.0, 60.0] (needs at least +2.0, interval above 0)
**A. paper's plain RAG: TRIAL SIZE, NOT A RESULT: FAIL**   EM +0.0 [0.0, 0.0] (needs at least +2.0, interval above 0)
**A. paper's best agent: TRIAL SIZE, NOT A RESULT: FAIL**   EM +20.0 [0.0, 60.0] (needs at least +2.0, interval above 0)
**C. PAIR SCORING MATTERS AT SCALE: TRIAL SIZE, NOT A RESULT: FAIL**   part B, best pair minus best single passage +20.0 [0.0, 60.0] (needs the interval above 0)

### Where the gain comes from

| start | group | questions | EM before | EM after |
|---|---|---|---|---|
| B. BM25 over all of Wikipedia | repair completed the evidence | 2 | 0.0 | 50.0 |
| B. BM25 over all of Wikipedia | repaired, still incomplete | 2 | 0.0 | 0.0 |
| A. paper's plain RAG | repaired, still incomplete | 1 | 0.0 | 0.0 |
| A. paper's best agent | repair completed the evidence | 1 | 0.0 | 100.0 |

### Ablation at full scale, complete evidence (all picked cases, no model)

| start | cases | before | PairRepair | no gap check (best pair, always) | best single linked passage, always | next BM25 passage, always | pair minus single | gap check minus none |
|---|---|---|---|---|---|---|---|---|
| B. BM25 over all of Wikipedia | 5 | 0.0 | 40.0 | 40.0 | 20.0 | 0.0 | +20.0 [0.0, 60.0] | +0.0 [0.0, 0.0] |
| A. paper's plain RAG | 5 | 80.0 | 80.0 | 80.0 | 80.0 | 80.0 | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] |
| A. paper's best agent | 5 | 60.0 | 80.0 | 80.0 | 60.0 | 60.0 | +20.0 [0.0, 60.0] | +0.0 [0.0, 0.0] |

left out, original prompt too long: 0; repairs that did not fit: 0; unfinished answers: 0
Rules: reports/WIKI_ANSWER_RULES.md
