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

**Limits known in advance.** One model in this stage. Wikipedia passages with titles. If 1a to 1c pass, a second model follows before any general claim. The full page of arXiv 2610.12056 (answer order in structured output) has not been read yet and must be before we claim novelty.
