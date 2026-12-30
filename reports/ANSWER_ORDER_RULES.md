# Attempt 4, stage 2: final test (rules fixed 2026-12-28, before any score on these questions)

**Stage 1 (exploration, 234 two-chain questions, qwen2.5:7b).** A SUPPORTED: the repair set was worth -3.4 [-7.3, 0.4] EM with answer first and +9.8 [3.0, 16.7] with reasoning first; difference +13.2 [5.6, 20.9]. B KILLED: the chain-built output lost 8.1 [-15.4, -0.9] against plain reasoning-first; it is dropped.
What went wrong with answer first: 64 to 70% of its answers were something the question did not offer (the director's name in the cases read, not the film).

**Claim under test.** Better evidence can look worthless when the reader must answer before it reasons. Known and not claimed: reasoning-first is better on average.

**Data nobody in this project has scored.** 749 questions of the 2WikiMultiHopQA dev set (468 from a 500-question file with full passage lists, 281 more whose gold passages are in the joined corpus of 8,763 passages; 150 two-chain). 1,000 held-out HotpotQA questions never used for answers (their evidence coverage was part of the 2,500-question table; answers were not).

**Readers.** JSON answer first (paper); same fields, answer last; one line with the answer only; short text reasoning, then the answer. The last two show whether the effect is about order or about this JSON prompt.

**Verdicts, in fixed order. A later one counts only if the earlier one passed.**
- 1a. Two-chain questions: gain of the repair set with reasoning first minus its gain with answer first, at least +10 EM, 95% interval above 0.
- 1b. The same on all 749 questions: interval above 0. If it fails, the claim is limited to two-chain questions.
- 1c. The same with the two plain-text readers, all questions: interval above 0. If it fails, the claim is limited to this JSON prompt.

**Method (attempt 3 under the right reader, a new hypothesis on new data; its earlier kill stays on record).**
- 2a. Repair set against original evidence, reasoning first, all 749: at least +2 EM, interval above 0.
- 2b. Better than one change: interval above 0. Otherwise PairRepair remains the method.

**Back to our own finding.**
- 3. Paper's agent evidence against plain RAG evidence, both readers, 1,000 HotpotQA questions: HELPS / HURTS / NO DIFFERENCE SHOWN by the interval. If the agent's evidence HELPS with reasoning first, our Phase 3 conclusion holds only for the paper's own prompt, and the final report must say so.
- 4. PairRepair on plain RAG, both readers. Reported, no bar.

**Limits known in advance.** One model in this stage. Wikipedia passages with titles. If 1a to 1c pass, a second model follows before any general claim.

## Added 2026-12-29, before any stage 2 result was seen by the author of these rules
**No verdict, bar or prompt above is changed.** This records what the newly read literature predicts, so that the reading of the result is fixed too.
- arXiv 2610.12056 (main text and most of the appendix read; whole text searched for retrieval and evidence terms): field order (reasoning first or answer first), 5 models, GSM8K, LogicBench, MMLU, Spider. No retrieval, no evidence quality, no multi-hop QA. It owns "answer-first costs accuracy, most in small models". It does not test our interaction.
- **IRCoT (arXiv 2212.10509, Table 4) already crosses retrieval with the reader prompt** (direct against chain-of-thought, few-shot, GPT3 and Flan-T5-XXL, answer F1). Computed from its table, the retrieval gain with reasoning minus the gain with direct answers is NEGATIVE in 7 of 8 cells (-0.5 to -8.5; the exception is +2.3). No intervals can be computed from the table.
  - So crossing the two is NOT new, and on average over its questions the published direction is the opposite of 1b.
- **Prediction written down now:** 1a may pass, 1b may well fail.

| Outcome | What may be claimed |
|---|---|
| 1a fails | The finding is dropped. |
| 1a passes, 1b fails | Only: on questions that compare two chains, answering first hides evidence gains in a small model. |
| 1a passes, 1b interval entirely below 0 | As above, and on the full mix answer-first makes gains look LARGER, as in IRCoT. |
| 1a and 1b pass | The effect also holds on the 2Wiki mix, against IRCoT's direction; needs a second model and an explanation of the difference. |

An idea this suggests, for exploration only: the direction may depend on question type (hidden when the question offers options to choose from, not hidden in one-chain questions). It can be looked at in the saved log, but it needs its own rule and unused questions before it is claimed.


## Result, part 2wiki, qwen2.5:7b (2026-12-29, 736 questions, 13 left out for length)
| Verdict | Printed | Reading |
|---|---|---|
| 1a two-chain | PASS, +15.3 [5.3, 25.3] | Stage 1 (+13.2) confirmed on unused questions |
| 1b all questions | FAIL, +1.1 [-1.6, 3.8] | The claim is limited to two-chain questions, as the outcome table says |
| 1c plain text | NOT TESTED, +4.1 [1.2, 7.1] | Must not be claimed: 1b failed first |
| 2a repair set, reasoning first | PASS, +7.7 [5.3, 10.3] | Against the original evidence. One change alone gives most of it (38.6 against 32.5) |
| 2b better than one change | PASS, +1.6 [0.1, 3.3] | **Not accepted as a method result, see the next paragraph** |

**Error in these rules, found after the result.** Attempt 3 had fixed its final bar at "+2.0 or more against one change, interval above 0" (reports/REPAIR_SET_PROPOSAL.md). Rule 2b above asked only for an interval above 0, which is a lower bar for a killed idea. By the original bar +1.6 FAILS. PairRepair with one change stays the method; repair sets are not claimed as better.

## Second model, llama3.1:8b, rules fixed 2026-12-29 before its run
Same 2Wiki questions, the two JSON readers, three kinds of evidence (--short). It tests the model, not new questions.
- 1a and 1b: same bars as above. 1a FAIL means the finding holds for one model only and is reported that way.
- 2a: same bar. 2b: the original bar, at least +2.0 and an interval above 0.
- The table "Exploration only" in the report was added after the first model's verdicts were known. It splits the questions into two chains, one comparison (the question names the gold answer, or yes/no) and one chain; on the 468 questions with an official type the split agrees on all of them. Nothing in it may be claimed without its own rule and unused questions.

## Result, part hotpot, qwen2.5:7b (2026-12-29, 998 questions)
- 3: agent's evidence against plain RAG's: answer first -2.6 [-4.9, -0.3] HURTS; reasoning first -0.5 [-3.0, 2.2] NO DIFFERENCE SHOWN; change +2.1 [-0.5, 4.8]. The Phase 3 conclusion (no gain from the agent's evidence) holds with both orders. Harm is not claimed: it was not seen on the 1,500 questions of Phase 3.
- 4: PairRepair on plain RAG: +6.5 [5.0, 8.1] and +6.8 [5.1, 8.5]; change +0.3 [-1.2, 1.8].

## Result, second model, llama3.1:8b (2026-12-30, same 736 questions, --short)
- **1a FAIL:** +8.0 [0.0, 16.0], below the bar of +10. By the rule fixed before the run, the finding holds for one model only (qwen2.5:7b) and is reported that way.
- 1b NOT TESTED (+3.0 [0.4, 5.6], may not be claimed). 2a PASS (+4.5 [2.2, 6.8] against the original evidence). 2b NOT SHOWN (+0.1 [-1.4, 1.5]): repair sets are not better than one change.
- **The picture is different from qwen2.5:7b:** reasoning first lowers EM here (27.4 -> 17.8 on all questions, 39.3 -> 13.3 on two-chain questions, original evidence). The explanation "answering first makes the model give something the question did not offer" does not carry over: here that share is 23% with answer first and 67% with reasoning first. Why is not known; the answers themselves have not been read yet.
- On two-chain questions with answer first, better evidence lowers EM: repair set -8.0 [-14.0, -2.7].
