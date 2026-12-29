# Answer order, final test, part 2wiki

736 unused questions, 150 of them two-chain, qwen2.5:7b

| evidence | reader | all gold evidence | EM | F1 | EM two-chain | EM others |
|---|---|---|---|---|---|---|
| hybrid search | JSON, answer first (paper) | 46.6 | 25.8 | 31.9 | 18.0 | 27.8 |
| repair set | JSON, answer first (paper) | 80.4 | 32.5 | 40.6 | 15.3 | 36.9 |
| hybrid search | JSON, reasoning first | 46.6 | 32.5 | 37.2 | 56.7 | 26.3 |
| repair set | JSON, reasoning first | 80.4 | 40.2 | 48.1 | 69.3 | 32.8 |
| hybrid search | one line, answer only | 46.6 | 24.0 | 32.7 | 48.7 | 17.7 |
| repair set | one line, answer only | 80.4 | 27.0 | 39.1 | 44.7 | 22.5 |
| hybrid search | text, reasoning first | 46.6 | 31.5 | 37.8 | 45.3 | 28.0 |
| repair set | text, reasoning first | 80.4 | 38.6 | 47.3 | 50.7 | 35.5 |
| PairRepair, one change | JSON, answer first (paper) | 65.2 | 31.7 | 39.5 | 18.7 | 35.0 |
| PairRepair, one change | JSON, reasoning first | 65.2 | 38.6 | 46.1 | 66.0 | 31.6 |

gain from the repair set (EM, set minus original)

| reader | all questions | two-chain | others |
|---|---|---|---|
| JSON, answer first (paper) | +6.7 [4.6, 8.8] | -2.7 [-7.3, 2.0] | +9.0 [6.7, 11.4] |
| JSON, reasoning first | +7.7 [5.3, 10.3] | +12.7 [4.0, 21.3] | +6.5 [4.4, 8.7] |
| one line, answer only | +3.0 [0.8, 5.2] | -4.0 [-10.7, 2.7] | +4.8 [2.7, 6.8] |
| text, reasoning first | +7.1 [4.3, 9.8] | +5.3 [-4.0, 14.7] | +7.5 [5.1, 10.1] |

**1a. HIDDEN EVIDENCE, two-chain questions: PASS**   gain with reasoning first minus gain with answer first +15.3 [5.3, 25.3] (needs at least +10, interval above 0)
**1b. HIDDEN EVIDENCE, all question types: FAIL**   +1.1 [-1.6, 3.8] (needs the interval above 0)
**1c. ALSO WITH PLAIN-TEXT PROMPTS: NOT TESTED**   +4.1 [1.2, 7.1] (needs the interval above 0)
**2a. REPAIR SET WITH REASONING FIRST: PASS**   minus original, all questions +7.7 [5.3, 10.3] (needs at least +2, interval above 0)
**2b. BETTER THAN ONE CHANGE: PASS**   +1.6 [0.1, 3.3] on all questions, +3.3 [-4.0, 10.7] on two-chain questions

### What sort of answers on two-chain questions? (percent)

| evidence | reader | right | wrong choice from the question | wrong yes/no | something the question did not offer | no answer |
|---|---|---|---|---|---|---|
| hybrid search | JSON, answer first (paper) | 18 | 10 | 8 | 64 | 0 |
| repair set | JSON, answer first (paper) | 15 | 7 | 7 | 71 | 0 |
| hybrid search | JSON, reasoning first | 57 | 31 | 3 | 2 | 7 |
| repair set | JSON, reasoning first | 69 | 23 | 3 | 3 | 1 |
| hybrid search | one line, answer only | 49 | 33 | 7 | 11 | 0 |
| repair set | one line, answer only | 45 | 25 | 7 | 23 | 0 |
| hybrid search | text, reasoning first | 45 | 26 | 4 | 24 | 1 |
| repair set | text, reasoning first | 51 | 15 | 5 | 29 | 0 |

changes that did not fit: 6; unfinished answers: none; empty answers: none
