# Final report (Phase 6), 2026-12-28

**State of 2026-12-28. Newer results and the final claims: reports/PAPER_PLAN.md.**

**One command:** `python scripts\reproduce_all.py`. It rebuilds every table below from the saved answers, without Ollama, and compares 78 numbers and verdicts with this report. `--fresh` asks the models again (about 30 hours, tolerance 2 points).

**EM** = share of answers that match the gold answer exactly. All intervals are 95% intervals over questions unless stated.

## In short
1. We reproduced arXiv 2606.21553 (answer step). In its setup, the agent's lead over plain RAG comes from the answer prompt. With the same prompt, the agent's evidence gave no measurable gain.
2. PairRepair, a repair stage without LLM calls, improves that paper's plain RAG and its best agent, and passes on a second dataset with two models.
3. It fails its bar on MuSiQue, and similar methods exist. The novelty is narrow.

## What worked

### Reproduction, and what the agent's gain is made of (HotpotQA, 1,500 questions, qwen2.5:7b)
| EM | Plain prompt | Agent prompt |
|---|---|---|
| Plain RAG's evidence | 43.7 (paper 43.0) | 57.5 |
| Agent's evidence | 41.1 | 56.8 (paper 55.5) |

Agent minus plain as published: +13.1 [10.6, 15.6]. Prompt alone: +13.8 [11.5, 16.1]. Evidence alone: -0.7 [-2.7, 1.2].
The paper names iterative evidence accumulation as the primary driver of the gain over its baseline. Our swap does not support that for the comparison between its plain RAG and its best agent.

### PairRepair
Link passages that name each other's titles; score each linked candidate together with its partner by how much of the question they cover; change one passage only if that beats the best linked pair already held; at most 10 passages; no LLM call.

| Dataset | Model | Start | EM before | EM after | Change | Bar (+2.0, interval above 0) |
|---|---|---|---|---|---|---|
| HotpotQA | qwen2.5:7b | paper's best agent | 56.8 | 62.3 | +5.5 [4.3, 6.8] | PASS |
| HotpotQA | qwen2.5:7b | paper's plain RAG | 57.5 | 62.1 | +4.6 [3.4, 5.9] | PASS (needed above 0) |
| 2WikiMultiHopQA | qwen2.5:7b | hybrid search | 28.2 | 34.8 | +6.6 [4.9, 8.4] | PASS |
| 2WikiMultiHopQA | llama3.1:8b | hybrid search | 25.8 | 29.3 | +3.4 [1.8, 5.1] | PASS |
| MuSiQue | qwen2.5:7b | hybrid search | 16.4 | 18.0 | +1.6 [0.4, 2.8] | **FAIL** |
| MuSiQue | llama3.1:8b | hybrid search | 15.9 | 15.7 | -0.2 [-1.2, 0.8] | **FAIL** |

- The gain sits where the evidence was completed: EM 24.8 -> 55.9 (plain RAG) and 29.6 -> 64.0 (agent) on HotpotQA.
- Extra text does not explain it: the next search passage gave +0.0 and +1.2 on HotpotQA, neither shown to be above zero.
- It beat a KNIT-like baseline by +5.5 [3.5, 7.4] on 2WikiMultiHopQA and +2.4 [1.0, 3.9] on MuSiQue (qwen). That baseline is our simplification, not KNIT.
- Evidence improved in all ten released systems of the paper (nine distinct), by +14.4 to +36.9 points.
- Plain RAG with PairRepair scores 5.3 EM above the paper's best agent without it, same prompt (62.1 against 56.8). This comparison was chosen after the run; the command prints its interval.

## What failed
| Tried | Outcome |
|---|---|
| Earlier project: fault diagnosis and repair sets | Test design flawed (clean answers leaked through other passages); stopped, see AUDIT.md |
| Plain-first escalation | Dropped: +1.9 [-0.1, 3.9] against plain RAG with the agent prompt |
| PairRepair on MuSiQue | Below the bar with both models |
| Gap check | Does not raise EM (without it: +6.3 agent, +4.4 plain); it only avoids needless changes |
| Trained ranker | Passes the bar (+6.3, +5.0) but is not shown to beat the untrained version: +0.6 [-0.1, 1.2] |
| Pair scoring against single scoring, in answers | Shown for plain RAG (+3.6 [1.4, 6.0]), not for the agent (+1.6 [-0.6, 4.0]) |
| Format-gap warning sign for other papers | Flagged 8 of 14 known cases; not reliable enough to be a detector |

**Where PairRepair does not help.** On 2WikiMultiHopQA nearly all of the gain is in compositional questions (+15.9 qwen, +9.5 llama). When several passages are missing, one change rarely completes the evidence. When the evidence was already complete, EM moved by +0.6 (qwen) and -1.1 (llama).

## Confidence
| Claim | Confidence | Why |
|---|---|---|
| The paper's scores reproduce (answer step) | High | Within 1.3 EM on 1,500 questions |
| In this paper the gain is the prompt | High for this setup | Full 2x2 swap, rule fixed first; one model, one paper |
| Published agent gains are prompt effects in general | **Not claimed** | With matched prompts, other projects still showed 3 to 10 EM for multi-step retrieval |
| PairRepair raises EM on HotpotQA | High | Two systems, controls, held-out questions; one model |
| It raises EM on 2WikiMultiHopQA | High for qwen, medium for llama | Both pass; the llama interval starts at 1.8 |
| It works on 3- and 4-step questions | Low | MuSiQue fails |
| It works on all of Wikipedia, or on text without titles | Unknown | Largest corpus tried: 72,015 passages, evidence only; news data not reachable |
| It beats KNIT or SFR | Unknown | Neither published system was run |

## Is it actually new?
**The method: only narrowly.** Each main ingredient is published.
| Closest work | Overlap | What it leaves open |
|---|---|---|
| SFR, arXiv 2612.02064 | Fetches missing passages from outside the first results, no LLM at inference, same three datasets, corpora of 101,962 to 509,115 documents, larger evidence gain on MuSiQue (+7.35 and +9.38, against our +3.9; budgets and corpora differ, so not directly comparable) | Trained; always searches again; 70 documents; no answers generated |
| KNIT, arXiv 2612.30020 | Add-on stage; joint choice of linked passages; HotpotQA EM +4.42 on average | Only the pipeline's top 30; one LLM call per question; graph built with an LLM |
| Title Anchors 2612.36692, NeuroGraphDB | Title links without an LLM | Retrievers; passages not scored in pairs |

What we did not find elsewhere: an untrained, LLM-free repair that may leave the evidence alone, keeps to 10 passages, and is shown to raise answer accuracy on the released evidence of a published agent and its baseline under one shared prompt. This is a combination, not a new principle.

**The finding: partly.** arXiv 2606.11350 already warns that answer-prompt wording can confound comparisons, inside its own systems. We did not find a full evidence-by-prompt swap on a published agentic RAG paper.

**Strongest honest paper:** the two results together. A published agent's lead over plain RAG disappeared under a shared prompt, while one LLM-free evidence change added 4.6 EM to plain RAG. The search covered open pages up to today; it cannot prove that nothing closer exists.

## What a reader must be told
1. The reproduction covers the answer step. The paper's retrieved passages were reused.
2. "3 seeds" means three disjoint samples of 500 questions; decoding is at temperature 0.
3. The gap check became the main version after held-out evidence scores had been seen, but before any answers. The version without it also clears the bar.
4. In the Phase 5 run, three aborted calls were asked again until they worked (worst case 0.2 EM).
5. A 1,024-token answer limit was added for llama3.1:8b before its scores were seen. Unfinished answers count as wrong: 8 against 7 on 2WikiMultiHopQA, 6 against 9 on MuSiQue (repaired against original). If all 7 originals had been right, the llama gain would still be about +2.7.
6. 13 questions of 2WikiMultiHopQA were left out for length, in every arm.
7. Every corpus is built from its questions' own passages, which makes a linked passage more likely to be the right one than in all of Wikipedia.
8. The wider test was an added step, not one of the six planned phases.

## Before submitting a paper
1. Compare with a second-search baseline in the style of SFR, at the same 10 passages.
2. Test on a much larger corpus.
3. Have people judge a small sample of answers: the agent prompt raised EM by 13.8 but lowered "contains the gold answer" by 3.9, so part of the prompt effect is format.
