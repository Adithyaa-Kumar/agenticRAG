# RUN HISTORY: every run and test of this project
Compiled 2026-12-30 from EXPERIMENT_LOG.md, DECISION_LOG.md and the reports; every number is copied from there. Add one row after every run, failed ones included. Details: EXPERIMENT_LOG.md. Reasons: DECISION_LOG.md (D-numbers).
Model qwen2.5:7b on Ollama unless noted. [a, b] = 95% interval. "Where": L = user's laptop, W = workspace, saved data only.

## Part 1. First direction: fault diagnosis and repair sets with injected faults (closed)
| # | Date | Run | Data, size | Result | Verdict |
|---|---|---|---|---|---|
| 1 | 12-20/21 | Foundation gate, pipeline v1 to v4 (L) | MultiHop-RAG, 300 questions | with evidence 0.994, closed book 0.409, pipeline 0.903 (v1 leaked; v4 clean 0.903). qwen2.5:3b 0.97, not eligible | PASS |
| 2 | 12-21 | Phase 0 pilot 1 (L) | 15 | base failure 0.40 | FIX |
| 3 | 12-21 | Phase 0 pilot 2 (L) | 80 tried, 66 kept, 198 bundles | ambiguity 0 / .618 / .953 at D0/D1/D2 | GO |
| 4 | 12-22 | Phase 1 baselines (L) | same | exact family D0/D1/D2: leave-one-out 1.00/.87/.56, Shapley 1.00/.51/.16, LLM judge .38/.09/.02 | H1, H2 PASS; H3 not yet |
| 5 | 12-22 | Stress scale D0 to D3 (L) | 44 of 66 at D3 | D3 exact: leave-one-out .46, Shapley .00, judge .00 | H1 to H3 PASS; label stability not met |
| 6 | 12-22 | Phase 2 search methods (L) | D3, 39 failed bundles | levelwise 1.00 at 16.1 calls, our cluster method .72 at 20.2 | our "dependence-aware" claim DROPPED |
| 7 | 12-22 | Noise audit (L) | 12 bundles x 2 | same family in 14 of 24 reruns | label ceiling about 0.6 |
| 8 | 12-22 | Mechanism of non-monotone repair (L) | stored data | 1.4% and 2.7% breaks per added copy | direction A NOT SUPPORTED |
| 9 | 12-22 | Aggregation rule (L) | stored data | best state accuracy .841 / .756 / .802 | DROPPED |
| 10 | 12-22 | C1 structure probe (L) | 816 questions | clues are parallel, no hops | not viable on MultiHop-RAG |
| 11 | 12-23 | C1 gate (L) | MuSiQue 3-hop, 150 tried, 40 usable | faults healed at hops 1 and 2 (85%, 80%), not at hop 3 (12%) | NO-GO |
| 12 | 12-23 | Redundancy analysis (L) | same 40 | confounded with hop position | NOT SUPPORTED |
| 13 | 12-23 | c1_read (L) | same 40 | corrupted passage read 34 / 27 / 40 of 40 | v1 run cancelled |
| 14 | 12-23 | C1 v2, notes agent (L) | 80 tried, 18 usable | structure .464; faults applied .44/.83/.94 | gate NOT-OK |
| 15 | 12-23 | Stage B structural audit (L) | stored data | v1: "blame the last hop" .74 against leave-one-out .79 | task too easy |
| 16 | 12-23 | Stage A replay certificate (L) | 200 prompts x 5 | identical .825 | NOT-CERTIFIED |
| 17 | 12-23 | Stage A2, fresh mode (L) | 200 prompts | .995 (nonce .88) | CERTIFIED, 9.5x slower |
| 18 | 12-23/24 | Stage C diagnosers (L) | 150 tried, 41 usable | recovery .80/.78/.12 by hop; judge .00/.11/.83 | C1, C2 PASS; C3 MISS; probe_regen 1.00 withdrawn (by construction) |
| 19 | 12-24 | Stage D copies at hop 3 (L) | 175 tried, 40 valid | D3 .849 against best floor .38 | PASS |
| 20 | 12-24 | Stage E1 (L) | 37 failed at k=3 | leave-one-out .92; levelwise 1.00 at 3.43 probes, bound 3.22 | METHOD-FAIL |
| 21 | 12-24 | E-tau (L) | same | one copy is enough in 35 of 37 | descriptive |
| 22 | 12-24 | Stage F pilot hop 2 (L) | 40 tried, 7 valid | 0 of 7 failed | STOP |
| 23 | 12-25 | Stage F hop 1, pilot and full (L) | 139 tried, 30 valid | failed 3 / 4 / 9 of 30 | H3 UNDERPOWERED |
| 24 | 12-25 | Code and leakage audit (L, W) | 759 questions | clean answer named elsewhere .94/.91/.06 by hop | fault design FLAWED |
| 25 | 12-26 | Stage G pilot (L) | 84 tried, 15 valid | +0.10 [-0.03, 0.27], needed +0.20 | PILOT-STOP |
| - | 12-26 | Stage H | - | never run | on hold |

## Part 2. Reproduction and method search (present direction)
| # | Date | Run | Data, size | Result | Verdict |
|---|---|---|---|---|---|
| 26 | 12-26 | Level 1 of arXiv 2606.21553 (W) | 5,000 x 10 systems | EM and F1 match 10 of 10 | PASS |
| 27 | 12-26 | Attempt 1, plain-first, saved answers (W) | 2,500 + 2,500 | +3.1 and +2.9 EM against the agent, prompts not equal | tested in 28 |
| 28 | 12-27 | Phase 3, evidence x prompt (L) | HotpotQA 1,500, 6,500 calls | EM 43.7 / 57.5 / 41.1 / 56.8; prompt +13.8 [11.5, 16.1], evidence -0.7 [-2.7, 1.2] | reproduction PASS; prompt claim SUPPORTED; attempt 1 DROPPED (+1.9 [-0.1, 3.9]) |
| 29 | 12-27 | Attempt 2, PairRepair, evidence (W, L) | HotpotQA 2,500 | complete evidence 74.7 -> 89.2 (plain), 68.5 -> 85.8 (agent) | go |
| 30 | 12-27 | PairRepair, answers (L) | HotpotQA 1,500, 5,183 calls | agent +5.5 [4.3, 6.8], plain +4.6 [3.4, 5.9] | SURVIVES |
| 31 | 12-27/28 | Wider test (L) | 2Wiki 987, MuSiQue 1,000, 5,949 calls | 2Wiki +6.6 [4.9, 8.4]; MuSiQue +1.6 [0.4, 2.8] | PASS; FAIL |
| 32 | 12-28 | Wider test, llama3.1:8b (L) | same, 2,931 calls | 2Wiki +3.4 [1.8, 5.1]; MuSiQue -0.2 [-1.2, 0.8] | PASS; FAIL |
| 33 | 12-28 | reproduce_all.py (L) | all of Part 2 so far | 78 of 78 values | REPRODUCED |
| 34 | 12-28 | Attempt 3, repair sets, stage 1 (L) | 2Wiki two-chain 234, 146 calls | complete evidence 9.4 -> 73.9, EM -2.1 [-6.0, 1.7] | KILLED |
| 35 | 12-28 | Attempt 4, answer order, stage 1 (L) | same 234, 754 calls | +13.2 [5.6, 20.9]; chain-built output -8.1 [-15.4, -0.9] | SUPPORTED; 4b KILLED |
| 36 | 12-29 | Attempt 4, final, 2Wiki (L) | 736 unused, 4,946 calls | two-chain +15.3 [5.3, 25.3]; all +1.1 [-1.6, 3.8]; repair sets over one change +1.6 [0.1, 3.3]; PairRepair +5.8 [3.9, 7.9] and +6.1 [3.8, 8.4] | 1a PASS; 1b FAIL; repair sets below their bar (+2.0) |
| 37 | 12-29 | Attempt 4, final, HotpotQA (L) | 998 unused answers, 4,796 calls | agent's evidence -2.6 [-4.9, -0.3] and -0.5 [-3.0, 2.2]; PairRepair +6.5 [5.0, 8.1] and +6.8 [5.1, 8.5] | no gain from the agent's evidence; PairRepair confirmed |
| 38 | 12-30 | Attempt 4, llama3.1:8b (L) | 736, 2,616 calls | two-chain +8.0 [0.0, 16.0], needed +10; PairRepair +1.5 [-0.3, 3.3] and +4.3 [2.2, 6.5] | FAIL, one model only |
| 39 | 12-30 | Attempt 5, gap signal to predict wrong answers (W) | Phase 3 answers, 1,500 | AUC .772 -> .773 (plain), .758 -> .765 (agent) against the answer's own log-probability | DROPPED, no useful gain |
| 40 | 12-30 | Attempt 6, reading: order passages, or keep only the best pairs (W) | Phase 3 answers; 2,500 explored | with complete evidence EM is 69.0 whatever the place of the later gold passage (59 to 71 where n >= 29); the best 3 pairs keep complete evidence for 70.6% against 88.7% | DROPPED before any model run |
| 41 | 12-30 | Attempt 7, links through a shared rare name, evidence only (W) | used questions: MuSiQue 1,000, 2Wiki 1,000, HotpotQA 2,500 | see below | LEAD, second look at an idea set aside on 12-27 (D48) |
| 42 | 12-30 | PairRepair against 5,233,329 Wikipedia passages, evidence only (L) | HotpotQA 2,500 x 2 + 1,000 | complete evidence: plain 74.7 -> 83.7, +9.0 [7.8, 10.1]; agent 68.5 -> 78.9, +10.4 [9.2, 11.6]; BM25 over Wikipedia 38.3 -> 57.4, +19.1 [16.7, 21.6] | PASS, all three |
| 43 | 12-30 | Answers at Wikipedia scale, and pair-score ablation (L) | same questions, 4,121 new calls + trial | EM: BM25 over Wikipedia 44.4 -> 52.6, +8.2 [6.3, 10.1]; plain 57.7 -> 61.3, +3.6 [2.6, 4.5]; agent 56.2 -> 60.0, +3.8 [3.0, 4.8]; pair minus single scoring +9.9 [7.4, 12.3] points of evidence; gap check -0.1 [-0.7, 0.5] | PASS, all four; gap check adds nothing |
| 44 | 12-30 | Nine released agent configurations against plain RAG, same prompt, exploration (W) | Phase 3 questions, 1,500, no calls | adjusted differences -10.3 to -0.7 EM; highest upper end +1.2; as published +2.9 to +12.5 | no configuration gains; confirmation on 998 others pending (scripts/nine_agents.py) |
| 45 | 12-30 | PairRepair evidence by question type (W) | HotpotQA held-out 2,500, small corpus | bridge (2,036): plain +17.7 [16.1, 19.4], agent +21.3 [19.6, 23.1]; comparison (464): +0.0 and -0.2 [-0.6, 0.0] | descriptive |
| 47 | 12-30 | Nine agent configurations, CONFIRMATION (L) | HotpotQA, 998 others, no calls | adjusted -11.6 to -2.6 EM, highest upper end -0.3; as published +3.0 to +12.0 | SUPPORTED |
| 48 | 12-30 | Plain RAG cut to each agent's number of passages, evidence only (W) | HotpotQA held-out 2,500 | agent minus plain -2.9 [-4.6, -1.3] (hybrid) to -41.9 [-44.1, -39.7] (1 step) | plain RAG more complete than all nine; added after row 47 |
| 49 | 12-31 | PairRepair against and on top of Title Anchors, EVIDENCE (L) | 2Wiki and MuSiQue, 1,000 each, no answer calls | rebuild: Recall@5 gain +15.5 on 2Wiki (paper +20.02) and +6.3 on MuSiQue (paper +6.07). Complete evidence hybrid / + PairRepair / walk / walk + PairRepair: 2Wiki 46.7 / 68.4 / 79.4 / 88.9; MuSiQue 26.7 / 30.6 / 37.4 / 39.1. Head to head -11.0 [-14.1, -7.9] and -6.8 [-10.0, -3.6]; PairRepair on the walk +9.5 [7.7, 11.4] and +1.7 [0.6, 2.8] | **WITHDRAWN: faulty copy of Title Anchors** (missing title anchors, D76); replaced by rows 58 and 59 |
| 57 | 12-31 | The same, ANSWERS on 2Wiki with the faulty copy (L) | 2Wiki, 847 of 1,000 questions (153 dropped, prompt too long) | EM hybrid 28.8, + PairRepair 34.8, walk 33.3, walk + PairRepair 34.6; PairRepair on the walk +1.3 [0.2, 2.5]; hybrid + PairRepair minus walk +1.5 [-1.2, 4.3] | **WITHDRAWN: faulty copy (D76)** and questions dropped (D78); replaced by row 59 |
| 58 | 12-31 | Corrected copy of Title Anchors, EVIDENCE (W) | authors' sets, 1,000 each, all-MiniLM, top 10 | Recall@5 gain over dense: 2Wiki +22.5 [20.7, 24.2] (faulty +17.0; paper +20.1), HotpotQA +10.8 [9.1, 12.6] (faulty +7.0; paper +4.1). Complete evidence dense / + PairRepair / walk / walk + PairRepair: 2Wiki 33.8 / 60.5 / 78.4 / 81.5, HotpotQA 63.9 / 84.2 / 82.4 / 89.8, MuSiQue 21.6 / 28.2 / 38.7 / 40.5; PairRepair on the walk +3.1 [2.1, 4.2], +7.4 [5.7, 9.2], +1.8 [0.6, 3.0]. MuSiQue Recall@5 gain +6.8 [5.3, 8.5] (faulty +6.5; paper +6.0) | their method stronger on 2Wiki and MuSiQue, close on HotpotQA (no test made); to be repeated on the laptop |
| 59 | pending | Corrected copy, evidence and answers, 2Wiki and MuSiQue (L) | 1,000 each | not run yet | rules in reports/TITLE_ANCHOR_RULES.md |
| 60 | pending | Title Anchors in the second study's collection, against its agents and PairRepair (L) | HotpotQA validation, same 1,000 questions, 91,350 passages | not run yet; dry run with filler data only | rules and predictions in reports/TITLE_ANCHOR_AGENTS_RULES.md |
| 46 | 12-31 | Wikipedia scale, part B, llama3.1:8b (L) | HotpotQA, same 1,000 questions, 1,712 calls | EM 41.1 -> 46.8, +5.7 [4.1, 7.4]; F1 +5.6 [4.1, 7.2]; evidence as in row 42 | PASS (bar +2.0) |
| 50 | 12-31 | Second agent study, full agent, same number of passages, + PairRepair, ANSWERS (L) | HotpotQA validation, 1,000 new questions, 3,525 calls + trial | EM: plain RAG 5 passages 30.3, as many passages 33.2, full agent 37.9, plain + PairRepair 44.8, agent + PairRepair 46.0. Agent minus plain +4.7 [2.6, 6.9]; PairRepair on plain +11.6 [9.4, 13.8], on the agent +8.1 [6.2, 10.1]; plain + PairRepair minus agent +6.9 [4.4, 9.5]; agent + PairRepair minus plain + PairRepair +1.2 [-0.8, 3.2] (added after the run) | V1 REAL GAIN (against claim 1); V2 PASS; V3 BETTER |
| 56 | 12-31 | The same with their best system, two fixed searches (L) | same 1,000, 3,089 calls | EM: plain RAG as many passages 32.6, two searches 39.2, plain + PairRepair 43.4, two searches + PairRepair 45.2. Two searches minus plain +6.6 [4.4, 8.8]; PairRepair on plain +10.8 [8.7, 13.0], on two searches +6.0 [4.4, 7.6]; plain + PairRepair minus two searches +4.2 [1.9, 6.5]; both with PairRepair +1.8 [-0.1, 3.7] (no verdict) | V1 REAL GAIN; V2 PASS; V3 BETTER |
| 55 | 12-31 | Second agent study, same number of passages, EVIDENCE (L) | same 1,000, no answer calls; search check 97.2% (needs 90%) | complete evidence: plain RAG 5 passages 29.4; full agent 45.6 against plain RAG with as many passages 37.1 (+8.5 [5.8, 11.2]); two fixed searches 57.3 against 37.2 (+20.1 [17.2, 23.0]); agent without decomposition 50.8 against 34.8 (+16.0 [13.6, 18.4]). Plain RAG + PairRepair 68.2, +31.1 [28.3, 34.0] over plain RAG and +22.6 [19.3, 25.9] over the full agent, same size, no model call | search VALID. The agent finds better evidence here: limits claim 1. PairRepair stronger than all three systems on evidence |
| 61 | 12-31 | Full audit of code, data overlap, baselines and scoring (W) | see STATE.md | no second fault; exchange-only gain on the first study's agent +17.0 instead of +17.3 points of evidence | laptop part (reproduce_all.py, saved logs) pending |
| 51 | pending | Both claims with llama3.1:8b, answer first (L) | HotpotQA, 998 questions, up to 2,994 calls | not run yet | rules in reports/SECOND_MODEL_RULES.md |
| 52 | 12-30 | Second agent study, released logs only (W) | same 1,000; 295 with known gold articles | agent +5.4 EM [3.3, 7.5] and two fixed searches +8.3 [6.1, 10.6] over plain RAG with 5 passages (gpt-4o-mini); passages 9.7 and 8.5 against 5; complete evidence 29.2 (plain), 45.4 (agent), 57.3 (two searches) | descriptive, seen before the rules of row 50 |
| 53 | 12-30 | PairRepair on 100-word pieces (W) | Phase 3 questions, 1,500, used | complete evidence 75.1 -> 89.3 (+14.3 [12.5, 16.1]); whole introductions 89.7 (+14.6) | works unchanged on pieces |
| 54 | 12-30 | Rebuilt search of the second study, partial index (W) | 14,135 of 66,581 articles | 1,028 of their 1,051 saved passages present there rank first (97.8%) | recipe right, guard of 90% is realistic |

**Row 41, complete evidence in %, one change, BM25 start (HotpotQA: the paper's evidence). Five link settings were tried; all are shown.**
| Links | MuSiQue (before 16.5) | 2Wiki (40.9) | HotpotQA plain (74.5) | HotpotQA agent (67.6) |
|---|---|---|---|---|
| title (PairRepair) | 22.2 | 64.5 | 88.8 | 86.6 |
| name in at most 10 passages | 25.5 | 53.0 | 82.8 | 78.4 |
| title and name, 10 | 24.9 | 57.5 | 87.3 | 84.4 |
| name in at most 30 passages | 24.2 | 52.6 | 83.0 | 78.6 |
| title and name, 30 | 24.7 | 56.9 | 86.3 | 83.0 |
Why MuSiQue fails with titles: all missing passages are one title link away in 30.9% of its incomplete questions, against 94.6% on 2Wiki; with rare names added 48.6%.

## Count for the paper
Seven method attempts in Part 2: one survives (PairRepair), one is limited to one model (answer order), four dropped or killed (plain-first, repair sets with the chain-built output, trust signal, reading order), one open lead (rare names). Part 1 gave no method that passed.
