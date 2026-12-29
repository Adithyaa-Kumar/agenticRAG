# Answer order, final test, part 2wiki

5 unused questions, 1 of them two-chain, qwen2.5:7b

| evidence | reader | all gold evidence | EM | F1 | EM two-chain | EM others |
|---|---|---|---|---|---|---|
| hybrid search | JSON, answer first (paper) | 20.0 | 0.0 | 24.9 | 0.0 | 0.0 |
| repair set | JSON, answer first (paper) | 60.0 | 0.0 | 16.0 | 0.0 | 0.0 |
| hybrid search | JSON, reasoning first | 20.0 | 20.0 | 36.0 | 100.0 | 0.0 |
| repair set | JSON, reasoning first | 60.0 | 20.0 | 49.3 | 100.0 | 0.0 |
| hybrid search | one line, answer only | 20.0 | 20.0 | 43.3 | 100.0 | 0.0 |
| repair set | one line, answer only | 60.0 | 0.0 | 17.2 | 0.0 | 0.0 |
| hybrid search | text, reasoning first | 20.0 | 0.0 | 11.4 | 0.0 | 0.0 |
| repair set | text, reasoning first | 60.0 | 0.0 | 11.4 | 0.0 | 0.0 |
| PairRepair, one change | JSON, answer first (paper) | 40.0 | 0.0 | 16.0 | 0.0 | 0.0 |
| PairRepair, one change | JSON, reasoning first | 40.0 | 20.0 | 49.3 | 100.0 | 0.0 |

gain from the repair set (EM, set minus original)

| reader | all questions | two-chain | others |
|---|---|---|---|
| JSON, answer first (paper) | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] |
| JSON, reasoning first | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] |
| one line, answer only | -20.0 [-60.0, 0.0] | -100.0 [-100.0, -100.0] | +0.0 [0.0, 0.0] |
| text, reasoning first | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] |

**1a. HIDDEN EVIDENCE, two-chain questions: TRIAL SIZE, NOT A RESULT: FAIL**   gain with reasoning first minus gain with answer first +0.0 [0.0, 0.0] (needs at least +10, interval above 0)
**1b. HIDDEN EVIDENCE, all question types: TRIAL SIZE, NOT A RESULT: NOT TESTED**   +0.0 [0.0, 0.0] (needs the interval above 0)
**1c. ALSO WITH PLAIN-TEXT PROMPTS: TRIAL SIZE, NOT A RESULT: NOT TESTED**   +20.0 [0.0, 60.0] (needs the interval above 0)
**2a. REPAIR SET WITH REASONING FIRST: TRIAL SIZE, NOT A RESULT: FAIL**   minus original, all questions +0.0 [0.0, 0.0] (needs at least +2, interval above 0)
**2b. BETTER THAN ONE CHANGE: TRIAL SIZE, NOT A RESULT: NOT SHOWN**   +0.0 [0.0, 0.0] on all questions, +0.0 [0.0, 0.0] on two-chain questions

### What sort of answers on two-chain questions? (percent)

| evidence | reader | right | wrong choice from the question | wrong yes/no | something the question did not offer | no answer |
|---|---|---|---|---|---|---|
| hybrid search | JSON, answer first (paper) | 0 | 0 | 0 | 100 | 0 |
| repair set | JSON, answer first (paper) | 0 | 0 | 0 | 100 | 0 |
| hybrid search | JSON, reasoning first | 100 | 0 | 0 | 0 | 0 |
| repair set | JSON, reasoning first | 100 | 0 | 0 | 0 | 0 |
| hybrid search | one line, answer only | 100 | 0 | 0 | 0 | 0 |
| repair set | one line, answer only | 0 | 0 | 0 | 100 | 0 |
| hybrid search | text, reasoning first | 0 | 0 | 0 | 100 | 0 |
| repair set | text, reasoning first | 0 | 0 | 0 | 100 | 0 |

changes that did not fit: 0; unfinished answers: none; empty answers: none
