# Paper plan: claims, final tables, outline
Made 2027-01-01 after the last run. Every number comes from reports/RUN_HISTORY.md (row numbers in brackets). EM and F1 in percent, differences in points, [95% interval over questions]. Reader qwen2.5:7b unless noted. "Evidence" = share of questions whose passages include all gold articles.

## 1. The message
**Agentic RAG can look better than it is. With the same answer prompt and the same number of passages, one published gain disappears and another shrinks. What is missing is often one title link away, and a step without any LLM call finds much of it.**

Working titles (choose or change):
- What Does Agentic RAG Really Gain? A Controlled Re-evaluation of Two Released Systems and a Training-Free Evidence Repair
- Prompt, Budget or Evidence? Separating the Sources of Gain in Agentic Multi-Hop RAG

## 2. Contributions
1. A controlled re-evaluation of the released outputs of two agentic RAG studies: same prompt, same number of passages, intervals over questions.
2. In the first study the agent's gain comes from the answer prompt, not from its evidence, and the hand check shows no real gain in correct answers. The second study is the counter-example: a real gain remains, smaller than reported against 5 passages.
3. PairRepair: changes at most one passage, no LLM call, no training, works on the passages of any system. Tested on plain RAG, on both studies' systems and over all of Wikipedia, with two reader models.
4. A fair comparison with the two closest methods, Title Anchors and TitleBridge, wins and losses.

Not ours, so cite: equal budgets (DOS RAG, Fishing for Answers), title links to pages outside the pool (TitleBridge), replace at fixed size (SEAL-RAG), joint scoring of connected passages (PAGE-RAG), prompt effects (2606.11350), exact match underrates long answers (Kamalloo et al.).

## 3. Final tables
**T1. First study (arXiv 2606.21553), HotpotQA, 1,500 questions: evidence and prompt exchanged [28]**
| Evidence | Plain prompt, EM | Agent's prompt, EM |
|---|---|---|
| plain RAG | 43.7 | 57.5 |
| best agent | 41.1 | 56.8 |
Prompt +13.8 [11.5, 16.1]. Agent's evidence, same prompt -0.7 [-2.7, 1.2].
Checks: 998 other questions -2.6 [-4.9, -0.3] and -0.5 [-3.0, 2.2] (two answer orders) [37]; llama3.1:8b -0.4 [-2.7, 1.9] [51]; nine configurations, adjusted, -11.6 to -2.6, as published +3.0 to +12.0 [47].

**T2. Is the prompt gain real? 100 answers marked by hand [70]**
| | Plain prompt | Agent's prompt | Difference |
|---|---|---|---|
| EM | 43.7 | 57.5 | +13.8 [11.5, 16.1] |
| corrected by hand | 76.2 | 67.0 | -9.3 [-19.0, 0.4] |
| answer contains the reference, all 1,500 [71] | 66.3 | 62.3 | -3.9 [-5.9, -2.1] |

**T3. Second study (Saravanan), HotpotQA, 1,000 questions, same prompt, same number of passages [50, 55, 56, 60, 66]**
| Evidence, size of the full agent | Evidence | EM | F1 | EM with PairRepair |
|---|---|---|---|---|
| plain RAG | 37.1 | 33.2 | 42.2 | 44.8 |
| full agent (5.1 LLM calls) | 45.6 | 37.9 | 48.2 | 46.0 |
| Title Anchors | 63.3 | 42.9 | 53.3 | 47.5 |
Agent minus plain RAG +4.7 [2.6, 6.9] (against plain RAG with 5 passages +7.6 [5.5, 9.8]). Plain RAG + PairRepair minus agent +6.9 [4.4, 9.5]. Title Anchors minus agent +5.0 [2.3, 7.7]. PairRepair on Title Anchors +4.6 [3.0, 6.2]; plain RAG + PairRepair minus Title Anchors +1.9 [-0.6, 4.4].
Their best system (two fixed searches, own size): plain RAG 32.6, system 39.2, + PairRepair 45.2, plain RAG + PairRepair 43.4; system minus plain RAG +6.6 [4.4, 8.8]; plain RAG + PairRepair minus system +4.2 [1.9, 6.5].

**T4. Gain of PairRepair in EM**
| Data | Start | qwen2.5:7b | llama3.1:8b |
|---|---|---|---|
| HotpotQA, 1,500 | plain RAG / best agent, first study | +4.6 [3.4, 5.9] / +5.5 [4.3, 6.8] [30] | |
| HotpotQA, 998 | plain RAG | +6.5 [5.0, 8.1] [37] | +4.7 [3.3, 6.2] [51] |
| All of Wikipedia, 1,000 | BM25 | +8.2 [6.3, 10.1] [43] | +5.7 [4.1, 7.4] [46] |
| All of Wikipedia, 2,500 | plain RAG / best agent | +3.6 [2.6, 4.5] / +3.8 [3.0, 4.8] [43] | |
| Second study, 1,000 | plain RAG / full agent | +11.6 [9.4, 13.8] / +8.1 [6.2, 10.1] [50] | |
| 2Wiki, 987 | hybrid search | +6.6 [4.9, 8.4] [31] | +3.4 [1.8, 5.1] [32] |
| 2Wiki, 736 | hybrid search | +5.8 [3.9, 7.9] [36] | +1.5 [-0.3, 3.3] [38] |
| MuSiQue, 1,000 | hybrid search | +1.6 [0.4, 2.8], below the bar of 2 [31] | -0.2 [-1.2, 0.8] [32] |

**T5. Against the closest methods, evidence**
| Collection | Start | PairRepair | TitleBridge | Title Anchors |
|---|---|---|---|---|
| HotpotQA small set, 10 passages [65] | 71.0 | 87.6 | 87.5 | |
| 2Wiki, 10 [65] | 37.6 | 62.9 | **77.9** | |
| MuSiQue, 10 [65] | 19.9 | 26.3 | 27.5 | |
| First study's collection, BM25, 10 [65] | 66.9 | **84.8** | 83.2 | |
| Second study, hybrid start, agent's size [67] | 45.3 | **72.9** | 64.1 | |
| All of Wikipedia, BM25, 10 [68] | 38.3 | 57.4 | 57.3 | |
| Second study, plain RAG start, agent's size [60] | 37.1 | **68.2** | | 63.3 |
| 2Wiki, other encoder, 10 [59] | 46.7 | 68.2 | | **94.1** |
| MuSiQue, other encoder, 10 [59] | 26.7 | 30.6 | | **38.0** |
Bold = difference with an interval that leaves out 0. Against TitleBridge in all 11 settings: 5 better, 4 no difference shown, 2 worse (2Wiki). Passages changed over all of Wikipedia 0.71 against 2.23.
Answers on 2Wiki [62]: hybrid 27.8, + PairRepair 34.3, Title Anchors 34.8, + PairRepair 35.3; PairRepair minus Title Anchors -0.5 [-2.9, 1.9] although its evidence is 25.9 points lower; on top of Title Anchors +0.5 [-0.1, 1.2] (FAIL).

**T6. What inside PairRepair does the work [43]**: pair score instead of single score +9.9 [7.4, 12.3] points of evidence over all of Wikipedia; gap check -0.1 [-0.7, 0.5], adds nothing.

**T7. Why reranking is not enough [63], and who finds the missing evidence [64] (exploration)**: of 632 questions of 2,500 where plain RAG lacks evidence, the best agent completes 24.6%, PairRepair 57.6%, neither 35.8%. Where plain RAG is complete, the agent loses it in 16.6%, PairRepair in 0.2%. A perfect reranker needs the first 50 to 500 passages to equal one link step, on MuSiQue only 20.

**T8. Tried and dropped (one short paragraph or an appendix)**: plain-first +1.9 [-0.1, 3.9]; repair sets -2.1 [-6.0, 1.7], later +1.6 over one change; chain-built output -8.1 [-15.4, -0.9]; answer-order effect passes with one model only; trust signal; passage order and pruning; rare-name links (open).

## 4. Must be said in the paper
- HotpotQA was written from linked Wikipedia introductions, which favours title links. MuSiQue fails.
- The first study's tests share 2,500 questions: not independent. The second study's 1,000 are others.
- First study: its released passages were reused, we did not run its retriever again; best agent reproduced within 1.3 EM.
- Hand check: 100 answers, one marker, who is an author; the form of an answer can show its prompt.
- TitleBridge and Title Anchors were rewritten by us and checked (TitleBridge: same lists as the authors' package; Title Anchors: Recall@5 92.2 against 92.6, 56.2 against 57.4). TitleBridge was not tested with answers. TitleBridge appeared one day after our method was fixed.
- Title Anchors on MuSiQue: evidence only, no answers. On 2Wiki the reader gains little from much better evidence.
- Two small reader models (7B and 8B); weak encoder in the second study.
- One of our comparison runs was withdrawn because our copy of Title Anchors had a fault; it was corrected and run again.
- Acknowledgments: Claude (Anthropic) was used for code, test design, checks and planning; name the sections where text help was used.

## 5. Never write
"first", "novel idea of title links", "state of the art", "proves"; "agents do not help"; "the agent's prompt is worse"; "PairRepair beats TitleBridge / Title Anchors" without the collection; "as good as Title Anchors on 2Wiki"; "improves every system".

## 6. Outline (order of writing in brackets)
| Section | Content | Tables, figures |
|---|---|---|
| I. Introduction (6) | agentic RAG is costly; gains are reported with different prompts and budgets; our question; contributions | |
| II. Related work (5) | agentic RAG and its evaluation; prompt and metric effects; linking and repair without LLM; gap table | gap table |
| III. Controlled re-evaluation (2) | the two studies; exchange of evidence and prompt; equal passages; measures; bootstrap | Fig. 1 design |
| IV. PairRepair (1) | title index, candidates, pair score, one exchange; example; cost | Fig. 2, Algorithm 1, notation |
| V. Experimental setup (3) | data, models, collections, baselines, fixed rules | setup table |
| VI. Results (4) | A first study, B is the gain real, C second study, D PairRepair, E closest methods, F ablation | T1 to T7, Fig. 3 |
| VII. Discussion and limits (7) | section 4 of this plan | |
| VIII. Conclusion (8), abstract last (9) | | |
Conference of 6 pages: keep T1, T2, T3, T5, one figure; the rest goes to the repository.

## 7. Read in full before writing section II (a person, not a summary)
TitleBridge 2612.45681; Title Anchors 2612.36692; PAGE-RAG 2608.29753; first study 2606.21553; Is Agentic RAG worth it? 2601.07711; 2606.11350; DOS RAG 2506.03989; Fishing for Answers 2509.04820; SEAL-RAG 2512.10787; Kamalloo et al. 2305.06984.
