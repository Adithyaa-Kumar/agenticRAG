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
