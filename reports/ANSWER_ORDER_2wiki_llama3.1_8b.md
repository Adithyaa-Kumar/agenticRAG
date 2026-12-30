# Answer order, final test, part 2wiki

736 unused questions, 150 of them two-chain, llama3.1:8b

| evidence | reader | all gold evidence | EM | F1 | EM two-chain | EM others |
|---|---|---|---|---|---|---|
| hybrid search | JSON, answer first (paper) | 46.6 | 27.4 | 35.3 | 39.3 | 24.4 |
| repair set | JSON, answer first (paper) | 80.4 | 28.9 | 38.6 | 31.3 | 28.3 |
| hybrid search | JSON, reasoning first | 46.6 | 17.8 | 29.3 | 13.3 | 18.9 |
| repair set | JSON, reasoning first | 80.4 | 22.3 | 36.6 | 13.3 | 24.6 |
| PairRepair, one change | JSON, answer first (paper) | 65.2 | 28.9 | 38.7 | 33.3 | 27.8 |
| PairRepair, one change | JSON, reasoning first | 65.2 | 22.1 | 36.2 | 18.0 | 23.2 |

gain from the repair set (EM, set minus original)

| reader | all questions | two-chain | others |
|---|---|---|---|
| JSON, answer first (paper) | +1.5 [-0.4, 3.4] | -8.0 [-14.0, -2.7] | +3.9 [2.0, 5.8] |
| JSON, reasoning first | +4.5 [2.2, 6.8] | +0.0 [-6.0, 6.0] | +5.6 [3.1, 8.2] |

**1a. HIDDEN EVIDENCE, two-chain questions: FAIL**   gain with reasoning first minus gain with answer first +8.0 [0.0, 16.0] (needs at least +10, interval above 0)
**1b. HIDDEN EVIDENCE, all question types: NOT TESTED**   +3.0 [0.4, 5.6] (needs the interval above 0)
**2a. REPAIR SET WITH REASONING FIRST: PASS**   minus original, all questions +4.5 [2.2, 6.8] (needs at least +2, interval above 0)
**2b. BETTER THAN ONE CHANGE: NOT SHOWN**   +0.1 [-1.4, 1.5] on all questions (needs at least +2, interval above 0), -4.7 [-10.7, 0.7] on two-chain questions

### What sort of answers on two-chain questions? (percent)

| evidence | reader | right | wrong choice from the question | wrong yes/no | something the question did not offer | no answer |
|---|---|---|---|---|---|---|
| hybrid search | JSON, answer first (paper) | 39 | 31 | 7 | 23 | 1 |
| repair set | JSON, answer first (paper) | 31 | 23 | 7 | 39 | 0 |
| hybrid search | JSON, reasoning first | 13 | 18 | 1 | 67 | 1 |
| repair set | JSON, reasoning first | 13 | 8 | 1 | 78 | 0 |

### Exploration only, no claim (added after the first model's verdicts were known)

| what | two chains (150) | one comparison (116) | one chain (470) | all (736) |
|---|---|---|---|---|
| one change minus original, answer first | -6.0 [-11.3, -1.3] | -1.7 [-5.2, 1.7] | +4.7 [2.8, 6.8] | +1.5 [-0.3, 3.3] |
| one change minus original, reasoning first | +4.7 [-0.7, 10.0] | -6.0 [-11.2, -1.7] | +6.8 [4.3, 9.6] | +4.3 [2.2, 6.5] |
| repair set minus one change, answer first | -2.0 [-6.7, 2.0] | +0.0 [0.0, 0.0] | +0.6 [0.0, 1.5] | +0.0 [-1.0, 1.0] |
| repair set minus one change, reasoning first | -4.7 [-10.7, 0.7] | -0.9 [-2.6, 0.0] | +1.9 [0.9, 3.2] | +0.1 [-1.4, 1.5] |
| repair set gain, reasoning first minus answer first, JSON | +8.0 [0.0, 16.0] | -5.2 [-11.2, 0.9] | +3.4 [0.9, 6.0] | +3.0 [0.4, 5.6] |
| one change gain, reasoning first minus answer first, JSON | +10.7 [4.0, 17.3] | -4.3 [-10.3, 1.7] | +2.1 [-0.2, 4.5] | +2.9 [0.7, 5.0] |

changes that did not fit: 6; unfinished answers: hybrid search / paper 6, repair set / paper 5, repair set / paper 1, hybrid search / reason 9, repair set / reason 7, PairRepair, one change / paper 5, PairRepair, one change / paper 1, PairRepair, one change / reason 7; empty answers: hybrid search / paper 6, repair set / paper 6, hybrid search / reason 9, repair set / reason 7, PairRepair, one change / paper 6, PairRepair, one change / reason 7
