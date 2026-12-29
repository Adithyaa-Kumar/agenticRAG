# Attempt 4, stage 1: does answering first hide the value of better evidence?

234 bridge-comparison questions of 2WikiMultiHopQA, qwen2.5:7b, hybrid search start. Exploration set. Blind guessing between the two options scores about 47.

| evidence | reader | questions | all gold evidence | EM | F1 |
|---|---|---|---|---|---|
| hybrid search | answer first (paper) | 234 | 1.3 | 20.1 | 20.5 |
| PairRepair | answer first (paper) | 234 | 9.4 | 18.8 | 19.0 |
| repair set | answer first (paper) | 234 | 73.9 | 16.7 | 16.8 |
| hybrid search | reasoning first | 234 | 1.3 | 61.5 | 62.0 |
| repair set | reasoning first | 234 | 73.9 | 71.4 | 72.0 |
| repair set | chain by chain (ours) | 234 | 73.9 | 63.2 | 63.8 |
| missing gold inserted | answer first (paper) | 112 | 100.0 | 24.1 | 24.5 |
| missing gold inserted | reasoning first | 112 | 100.0 | 80.4 | 80.4 |

value of the repair set (EM, set minus original): answer first -3.4 [-7.3, 0.4], reasoning first +9.8 [3.0, 16.7]
order alone (EM, reasoning first minus answer first): original evidence +41.5 [34.6, 48.3], repair set +54.7 [47.9, 61.5]
missing gold inserted (EM, minus original on the same 112 questions): answer first +0.9 [-5.4, 7.1], reasoning first +19.6 [9.8, 29.5]

**A. ANSWERING FIRST HIDES THE EVIDENCE GAIN: SUPPORTED**   difference between the two gains +13.2 [5.6, 20.9] (needs at least +10, interval above 0), and the gain with reasoning first +9.8 [3.0, 16.7] (needs at least +5, interval above 0)
**B. CHAIN READER: KILLED**   minus reasoning first, same evidence: -8.1 [-15.4, -0.9] (needs at least +5, interval above 0)
**NEXT: go to stage 2 with the hidden-evidence finding**

### What sort of answers are these? (percent)

| evidence | reader | right | wrong choice from the question | wrong yes/no | something the question did not offer | no answer |
|---|---|---|---|---|---|---|
| hybrid search | answer first (paper) | 20 | 5 | 11 | 64 | 0 |
| PairRepair | answer first (paper) | 19 | 3 | 11 | 67 | 0 |
| repair set | answer first (paper) | 17 | 3 | 11 | 70 | 0 |
| hybrid search | reasoning first | 62 | 22 | 6 | 6 | 5 |
| repair set | reasoning first | 71 | 15 | 5 | 7 | 2 |
| repair set | chain by chain (ours) | 63 | 15 | 4 | 18 | 0 |
| missing gold inserted | answer first (paper) | 24 | 2 | 11 | 63 | 0 |
| missing gold inserted | reasoning first | 80 | 10 | 5 | 4 | 1 |

chains given to the reader: {1: 2, 2: 222, 3: 9, 4: 1}; prompts that did not fit: 0; unfinished answers: 0

### Five answers to read (repair set, answer first -> chain by chain)

- Which film has the director who is older, God'S Gift To Women or Aldri Annet Enn Bråk? Gold: God'S Gift To Women. Answer first: 'Michael Curtiz'. Chain by chain: "God's Gift to Women".
- Which film whose director was born first, El Tonto or The Heart Of Doreon? Gold: The Heart Of Doreon. Answer first: 'Robert North Bradbury'. Chain by chain: 'The Heart of Doreon'.
- Do both films Interview With A Hitman and The Last Coupon have the directors from the same country? Gold: yes. Answer first: 'No'. Chain by chain: 'yes'.
- Do both directors of films Wrong Turn 5: Bloodlines and Dark River (2017 Film) have the same nationality? Gold: no. Answer first: 'No'. Chain by chain: 'No, they have different nationalities.'.
- Which film has the director who died first, The Goose Woman or You Can No Longer Remain Silent? Gold: You Can No Longer Remain Silent. Answer first: 'Clarence Brown'. Chain by chain: 'The Goose Woman'.
