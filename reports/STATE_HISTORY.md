# Full text of STATE.md as of 2026-12-29, before it was shortened
Nothing was removed. Later results are in STATE.md only.

# STATE (read first in every session)
Updated 2026-12-29

**Goal.** One credible AI/ML paper: a reproduced baseline, honest benchmark numbers, and **at least one method that finds or improves something in the relevant existing papers** (user requirement, 2026-12-26). A negative result is acceptable; a false positive is not.

**Phase.** Six phases done; all 78 results reproduced on the laptop. **Attempt 4, final test part 2wiki: the finding holds on two-chain questions only (1a PASS, 1b FAIL). Waiting for: part hotpot (qwen2.5:7b), then the second model (llama3.1:8b, --short).**

## Target (approved)
**Question.** When an agentic RAG paper reports a gain over plain RAG, how much comes from better evidence and how much from asking for the answer differently?
**Baseline.** arXiv 2606.21553, 5,000 HotpotQA questions, Qwen2.5-7B: plain RAG EM 43.1 / F1 54.0; best agent (hybrid) EM 55.0 / F1 63.5.
**Ground truth.** HotpotQA gold answers and gold supporting titles (human-made). No injected faults, no LLM labels.
**Analysis point.** The evidence-prompt swap: every evidence set with every answer prompt (2 x 2), same questions, same model. Two of the four cells do not exist in the paper.
**Main number.** Evidence effect = EM(agent evidence, agent prompt) - EM(plain evidence, agent prompt), against the published-style gap EM(agent, agent prompt) - EM(plain, plain prompt).

### Why this one (released answers, no model run)
Explored on a random 2,500; hypotheses fixed; then checked once on the other 2,500:
| Check on the held-out half | Plain RAG | Best agent (hybrid) | Difference, plain - agent [95%] |
|---|---|---|---|
| Exact match | 42.7 | 55.0 | -12.3 [-14.3, -10.4] |
| Answer contains the gold answer | 66.2 | 61.2 | +5.0 [3.3, 6.8] |
| All gold evidence retrieved | 74.7 | 68.5 | +6.2 [4.6, 7.9] |
- In 66% of the agent's exact-match wins, plain RAG's answer already contained the gold answer.
- Harsh version (bridge questions, plain answers over 12 words counted wrong): the agent still leads by 4.9 [2.8, 6.9], against 8.6 on exact match. So the gain may shrink, not vanish.
- 40 agent wins of this type read by the LLM assistant: about 33 plain answers correct but wordy, about 7 hedged or wrong.
- The two systems use different answer prompts (baseline/naive_rag.py against prompts/reason.yaml in the released code). The agent searches only its sub-questions, never the original question (agent/react_agent.py, _node_retrieve).

### Decision rule (fixed before any run)
Three disjoint samples of 500 questions, all four cells generated on the user's machine.
- SUPPORTED: evidence effect is below half of the published-style gap, 95% interval of (evidence effect - half the gap) entirely below 0.
- KILLED: evidence effect is at least 80% of the gap.
- Otherwise: report the split, no strong claim.
Reproduction gate first: the two original cells must land within 3 EM points of the paper on the same questions.

### Phase 2 results (reports/FORMAT_GAP_AUDIT.md, scripts/format_gap_audit.py, no model calls)
Format gap = exact-match gain minus contains-the-answer gain, paired by question.
- Same answer prompt (14 comparisons, 3 projects): -6.2 to -0.2. None flagged.
- 2606.21553, different prompts: +17.0 to +17.9.
- Blind test on the SIGIR 2026 release (14 distinct comparisons, all with different prompts): 8 flagged, 6 missed. So it is a warning sign, not a detector to rely on; small prompt differences go unseen.
- With the same prompt, multi-step retrieval still gains 3 to 10 EM. **Agentic gains are real in those studies.** The claim is about unfair comparisons, not about agents being useless.
- "Contains" against published human judgments (about 24,800 answers): precision 0.96-1.00, recall 0.66-0.90; ranks 4 of 20 system pairs against the humans, exact match 17 of 20. Caveat: my own reading of 40 HotpotQA cases put precision nearer 0.83.

### Novelty: PARTIALLY SUPPORTED
arXiv 2606.11350 already shows an answer-prompt confound inside its own system. Not found: measuring it across published papers, the released-outputs check, or a full evidence x prompt swap. "Search the original question too" is already published by the Liverpool project.

### Phase 3 run (approved): scripts/reproduce_ablation_paper.py
Four cells, evidence {plain, agent} x prompt {plain, agent}; "agent" is the paper's best system (hybrid). Three disjoint samples of 500 questions, all from the held-out half. 6,500 calls.
Three verdicts are printed, each with its rule fixed before the run:
1. Reproduction: the paper's own two cells within 3 EM points on the same questions, agent minus plain interval above 0. If missed, verdicts 2 and 3 are not evaluated.
2. Prompt or evidence: decision rule above.
3. Plain-first method: kill rule below.
Changes from the earlier plan, made before any run: the "full" agent is left out to make room for the two swapped cells; plain RAG's passages have no saved relevance scores, so the swapped agent prompt shows titles only, and a 500-question control removes the scores from the agent's own prompt to measure what that does.
Token log-probabilities are saved so that Phase 5 can compare the method with a standard confidence signal without a second run.

### Phase 3 RESULT (2026-12-27, user's laptop, qwen2.5:7b, 1,500 held-out questions, reports/REPRO_2606_21553.md)
| Evidence | Prompt | EM | F1 | Contains | EM in the paper, same questions |
|---|---|---|---|---|---|
| plain | plain | 43.7 | 54.4 | 66.3 | 43.0 |
| plain | agent | 57.5 | 65.4 | 62.3 | never tested |
| agent | plain | 41.1 | 52.0 | 63.8 | never tested |
| agent | agent | 56.8 | 64.2 | 60.8 | 55.5 |
1. **REPRODUCTION: PASS.** Off by +0.7 and +1.3 EM (tolerance 3); gain +13.1 [10.6, 15.6]. Answer step only: the paper's retrieved passages are reused, its retrieval was not rerun.
2. **GAIN IS MOSTLY THE PROMPT: SUPPORTED.** Evidence effect -0.7 [-2.7, 1.2]; prompt effect +13.8 [11.5, 16.1]. Evidence effect minus half the gap: -7.3 [-9.0, -5.5]. With the same prompt, no gain from the agent's evidence was detected; a gain above about 1.2 EM is unlikely in this setup.
3. **PLAIN-FIRST: DROPPED** by the fixed rule. +2.6 [0.9, 4.3] against the agent, but +1.9 [-0.1, 3.9] against plain evidence with the agent prompt.
Control: removing relevance scores changes EM by +0.0 [-2.0, 2.0] (500 questions).
Limits: one model, one dataset, one paper. The agent prompt raises EM but lowers "contains" by 3.9, so the gain looks like answer format rather than more correct answers; "contains" can also reward long or hedged answers, so human labels are still needed. Does not say agents are useless: with matched prompts, other projects still gain 3 to 10 EM.

### Phase 4 (2026-12-27, no model runs; details, numbers and fixed rules in reports/PHASE4_PROPOSAL.md)
- User requirement: the method must be a pipeline of at least moderate complexity, not a prompt change.
- Biggest loss: missing evidence. 81 to 85% of missing gold passages are one title link from evidence already held.
- Chosen: **PairRepair**. LLM-free link index, pair scoring, one budgeted change, trained ranker with abstain gate, same reader prompt; applied to other systems' evidence.
- Retrieval pilot on the explored half: full evidence 74.5 -> 88.4 (plain), 67.6 -> 86.4 (agent). Answers NOT tested yet; projected +2.7 and +3.6 EM.
- Weak on MuSiQue (15.5 -> 21.3). Novelty PARTIALLY SUPPORTED, narrow (NeuroGraphDB, SHREK, PAGE-RAG are close).
- Kill rule: agent gain on 1,500 held-out questions must be at least +2.0 EM with an interval above 0.

### Phase 5 (2026-12-27)
**Checked.** The user's Phase 3 log (6,500 rows) reproduces every number in reports/REPRO_2606_21553.md.
**Done, no model: evidence repair on the held-out half (reports/PAIR_REPAIR_EVIDENCE.md, command: python scripts/pair_repair.py --check).** Share of questions with all gold evidence:
| System | Before | Next BM25 passage (same size) | PairRepair | Questions changed |
|---|---|---|---|---|
| Plain RAG | 74.7 | 76.3 | 89.2 | 42% |
| Best agent (hybrid) | 68.5 | 74.0 | 85.8 | 43% |
All ten released systems improve, by +14.4 to +36.9 (nine distinct: "full" and "steps_3" are the same setup). The smallest system gains most of that from any extra passage (23.2 -> 52.0 with BM25, 60.2 with PairRepair).
**Amendment before the run** (reports/PHASE4_PROPOSAL.md): main version now includes the gap check; always-change is an ablation; ranker is judged with a 97.5% interval; the pilot's truncation error is corrected.
**Main threat to the evidence result:** the corpus holds only passages that HotpotQA attached to some question, so a linked passage is more likely to be gold than it would be in all of Wikipedia.

### Phase 5 RESULT (user's laptop, qwen2.5:7b, 1,500 held-out questions, same agent prompt, reports/PAIR_REPAIR.md)
| System | Evidence | All gold evidence | EM | F1 | EM change | Questions changed |
|---|---|---|---|---|---|---|
| Plain RAG | original | 75.1 | 57.5 | 65.4 | | |
| Plain RAG | PairRepair (main) | 89.7 | 62.1 | 70.5 | +4.6 [3.4, 5.9] | 44% |
| Plain RAG | trained ranker | 90.3 | 62.5 | 70.8 | +5.0 [3.9, 6.2] | 21% |
| Best agent | original | 69.1 | 56.8 | 64.2 | | |
| Best agent | PairRepair (main) | 86.0 | 62.3 | 70.4 | +5.5 [4.3, 6.8] | 44% |
| Best agent | trained ranker | 87.0 | 63.1 | 70.9 | +6.3 [5.0, 7.5] | 23% |
1. **MAIN VERSION: SURVIVES** (bar: agent at least +2.0, interval above 0; plain above 0).
2. **TRAINED RANKER: SURVIVES** on the 97.5% interval (agent [4.9, 7.7], plain [3.7, 6.4]). Not shown to beat the main version: +0.6 [-0.1, 1.2].
3. **Pair scoring gives better evidence: YES** (+6.4 and +9.4 points against link scored alone). In ANSWERS, against link scored alone, it is shown for plain RAG (+3.6 [1.4, 6.0]) but NOT for the agent (+1.6 [-0.6, 4.0]), 500 questions.
- Where the gain comes from: questions whose evidence was completed, EM 24.8 -> 55.9 (plain, 222) and 29.6 -> 64.0 (agent, 253). Everywhere else about 0.
- Ceiling (missing gold inserted, 500 questions): +9.2 and +10.4. PairRepair reaches about half (52%) and two fifths (40%) of it.
- The next BM25 passage gives +0.0 [-1.6, 1.6] and +1.2 [-0.4, 3.0], so extra text alone does not explain the gain.
- **The gap check does not raise EM** (without it: +4.4 and +6.3). It changes 44% of questions, not 100%, and breaks fewer right answers (0.8% and 0.5% against 1.9% and 1.5%).
- Drift check: 98% same answers, EM +0.2 [0.0, 0.8].
- **Deviation:** the server aborted 3 times ("token repeat limit") and those prompts were asked again until they worked. Worst case 0.2 EM. Fixed: from now on such an answer is empty and scored as wrong.
- Corpus size (explored half, evidence only, workspace check, not yet a repo script): gain for plain RAG 14.8 / 14.7 / 14.2 / 13.7 and the agent 19.6 / 19.3 / 18.7 / 18.0 points at 22,521 / 34,420 / 46,319 / 72,015 passages. Fades slowly; all of Wikipedia is about 70 times larger and is NOT tested.

### Novelty of PairRepair after the recheck: PARTIALLY SUPPORTED, NARROWER THAN BEFORE
- **KNIT (2612.30020, 18 Dec 2026) is the closest work.** Also a layer on existing pipelines, also picks linked passages that jointly cover the question; HotpotQA EM +4.42 on average over five pipelines. Differences: LLM-built graph (one call per passage where no graph exists), one LLM call per question, chooses inside the pipeline's top 30.
- Title Anchors (2612.36692, 22 Dec 2026): title links without an LLM, single-passage ranking; links gave nothing on news articles.
- Semantic Gain Graphs (2610.15285): LLM-scored passage pairs, not tied to the question.
- What is still ours: no LLM call anywhere in the repair, passages from outside the system's results, a decision to change nothing, tested on released agent systems with one shared prompt.
- **Do not claim** "first to score linked passages jointly" or "first plug-in repair".
- Stronger combined story: with a shared prompt the agent's evidence gave no measurable gain over plain RAG (Phase 3), while a repair without LLM calls gave +4.6 (Phase 5).

### Wider test (2026-12-27; rules in reports/WIDE_TEST_RULES.md, fixed before any answer)
The user asked what comes next after being offered (1) a wider test or (2) the report; the recommended option 1 was prepared. The user starts the run.
- Data: 2WikiMultiHopQA and MuSiQue, 1,000 questions each. Start: hybrid search. PairRepair frozen. Second model: llama3.1:8b, before and after only.
- Bar per dataset: at least +2.0 EM, interval above 0. Baseline: a KNIT-like selection inside the search's top 30 (my simplification, tuned on HotpotQA).
- Evidence only, BM25 start (real, no model):
| Dataset | Before | KNIT-like, top 30 only | Best possible inside the top 30 | PairRepair |
|---|---|---|---|---|
| 2WikiMultiHopQA | 40.9 | 44.7 | 48.1 | 64.3 |
| MuSiQue | 16.5 | 19.5 | 28.3 | 22.2 |
- Possible point of difference: KNIT states that it returns only passages already in the pipeline's pool. PairRepair can fetch passages from outside it (55% of 2Wiki questions, 66% of MuSiQue questions, BM25 start).
- Expectation written down: 2Wiki passes, MuSiQue probably fails. News text not tested (data not reachable).

### Wider test RESULT (user's laptop, qwen2.5:7b, hybrid search start, reports/WIDE_TEST_qwen2.5_7b.md)
| Dataset | Evidence | Questions | All gold evidence | EM | F1 | EM change |
|---|---|---|---|---|---|---|
| 2WikiMultiHopQA | hybrid search | 987 | 46.9 | 28.2 | 34.1 | |
| 2WikiMultiHopQA | PairRepair | 987 | 68.4 | 34.8 | 42.2 | +6.6 [4.9, 8.4] |
| 2WikiMultiHopQA | KNIT-like | 987 | 51.3 | 29.3 | 35.9 | +1.1 [-0.1, 2.3] |
| MuSiQue | hybrid search | 1000 | 26.7 | 16.4 | 25.8 | |
| MuSiQue | PairRepair | 1000 | 30.6 | 18.0 | 27.5 | +1.6 [0.4, 2.8] |
| MuSiQue | KNIT-like | 1000 | 30.0 | 15.6 | 25.3 | -0.8 [-2.0, 0.4] |
1. **2WikiMultiHopQA: PASS. MuSiQue: FAIL** (interval above 0, but +1.6 is below the bar of +2.0). Overall: PARTLY GENERAL.
2. **PairRepair beats the KNIT-like baseline on both:** +5.5 [3.5, 7.4] and +2.4 [1.0, 3.9] EM. That baseline is my simplification, NOT the published KNIT.
3. On 2Wiki the repaired evidence (68.4) is above the best possible inside the search's top 30 (55.5). On MuSiQue it is not (30.6 against 44.3).
4. **The 2Wiki gain sits in one question type:** compositional +15.9 EM (402 questions). Bridge-comparison -1.3, comparison +1.2, inference +0.9.
   Evidence only, BM25 start: comparison questions already have their evidence (97.5%); bridge-comparison needs 4 gold passages and usually lacks more than one, so one change rarely completes it (1.3 -> 6.4) although it adds a gold passage 70% of the time; inference evidence improves (51.9 -> 73.1) but the answers do not.
5. **Why MuSiQue is weak:** my written explanation (3 and 4 hops need more than one repair) is only part of it. With BM25, a gold passage is added in only 9% of 2-hop questions too, so title links or the pair score do not find the right passage there.
6. Ceiling with all gold evidence: +9.1 (2Wiki) and +12.4 EM (MuSiQue), first half of the questions.
Health: 13 questions left out for length, 8 changes skipped for length, no cut or aborted answers.

### Second model RESULT (llama3.1:8b, reports/WIDE_TEST_llama3.1_8b.md)
| Dataset | EM before | EM after | Change | Verdict |
|---|---|---|---|---|
| 2WikiMultiHopQA | 25.8 | 29.3 | +3.4 [1.8, 5.1] | PASS |
| MuSiQue | 15.9 | 15.7 | -0.2 [-1.2, 0.8] | FAIL |
Unfinished answers, repaired against original: 8 and 7 (2Wiki), 6 and 9 (MuSiQue). Compositional questions again carry the gain (+9.5).

### Novelty after the final recheck (2026-12-28): METHOD NARROW, FINDING PARTLY NEW
- **SFR (2612.02064) also completes evidence without an LLM and from outside the first results**, on the same three datasets and larger corpora. It is trained, always searches again, uses 70 documents and reports no answers.
- So "no LLM call" and "from outside the pool" are NOT ours alone. See the table in reports/FINAL_REPORT.md.

### Corrections that the report must state
- The gap check became the main version (D49) after held-out EVIDENCE scores had been seen; no answers had. Those scores did not favour it for the agent (85.8 against 86.7), and the version without it also clears the bar (+6.3, +4.4).
- Phase 3 reproduced the answer step only; the paper's retrieved passages were reused.
- "3 seeds" means three disjoint samples of 500 questions.

### Attempt 3 RESULT: repair sets, KILLED (2026-12-28, reports/REPAIR_SET_STAGE1.md)
234 two-chain questions, qwen2.5:7b. Full evidence 1.3 (original), 9.4 (one change), 73.9 (repair set); EM 20.1, 18.8, 16.7. Set minus one change -2.1 [-6.0, 1.7]; the bar was +5. With the missing gold inserted (112 questions) EM is 24.1.
**Cause, as far as the logs show:** the reader. Blind guessing would score about 47. The paper's prompt asks for the answer before the reasoning. On HotpotQA with full evidence, 11.5 to 12.5% of questions have a wrong answer while the gold answer stands in the model's own reasoning (string match, upper estimate). The two-chain answers themselves have not been read yet; stage 1 of attempt 4 prints what kind they are.
**This limits earlier results too:** every answer score in this project except the plain-prompt cells used the answer-first prompt. The comparisons stay fair, but the size of evidence gains may differ with a reasoning-first reader.
Plain RAG with PairRepair minus the paper's best agent, same prompt (chosen after the run): +5.3 [3.3, 7.4].

### Attempt 4, stage 1 RESULT (2026-12-28, exploration set, reports/CHAIN_READER_STAGE1.md)
| Evidence (234 two-chain questions) | EM, answer first (paper) | EM, reasoning first |
|---|---|---|
| hybrid search | 20.1 | 61.5 |
| repair set | 16.7 | 71.4 |
| missing gold inserted (112) | 24.1 | 80.4 |
- **A SUPPORTED:** the repair set is worth -3.4 [-7.3, 0.4] with answer first and +9.8 [3.0, 16.7] with reasoning first; difference +13.2 [5.6, 20.9].
- **B KILLED:** the output built from the chains scored 63.2, 8.1 below plain reasoning-first [-15.4, -0.9].
- Answer first gives something the question did not offer in 63 to 70% of cases; reasoning first in 4 to 7%.
- **Consequence:** the verdict on repair sets, the flat bridge-comparison results, and possibly the Phase 3 finding depend on the answer-first prompt. Stage 2 tests this. Until then, do not state "the agent's evidence gives no gain" without "under the paper's answer-first prompt".

### Novelty of attempt 4 after reading (2026-12-29): NARROWER THAN HOPED
- arXiv 2610.12056 is read: it owns the answer-order effect and has no retrieval test. No conflict.
- **IRCoT (2212.10509, Table 4) already crossed retrieval with direct and chain-of-thought readers.** From its numbers the retrieval gain is smaller with reasoning in 7 of 8 cells, the OPPOSITE direction to our stage 1. So the crossing is not new, and "answer-first hides evidence gains" must not be stated in general.
- Still not found in the literature: the effect on two-chain questions, where our stage 1 showed it. Outcome table fixed in reports/ANSWER_ORDER_RULES.md before any stage 2 result was seen. Bars unchanged.

### Attempt 4, final test, part 2wiki RESULT (2026-12-29, qwen2.5:7b, 736 unused questions, reports/ANSWER_ORDER_2wiki_qwen2.5_7b.md)
| Evidence | Full evidence | EM answer first | EM reasoning first | Two-chain (150): answer first | Two-chain: reasoning first |
|---|---|---|---|---|---|
| hybrid search | 46.6 | 25.8 | 32.5 | 18.0 | 56.7 |
| PairRepair, one change | 65.2 | 31.7 | 38.6 | 18.7 | 66.0 |
| repair set | 80.4 | 32.5 | 40.2 | 15.3 | 69.3 |
- **1a PASS:** on two-chain questions the repair set is worth -2.7 [-7.3, 2.0] with answer first and +12.7 [4.0, 21.3] with reasoning first; difference +15.3 [5.3, 25.3].
- **1b FAIL:** on all questions +1.1 [-1.6, 3.8]. The claim is limited to two-chain questions. On the other 586 questions the gain is +9.0 with answer first and +6.5 with reasoning first, the direction of IRCoT; difference not tested.
- **1c may not be claimed** (gate). On two-chain questions the plain-text reasoning reader shows +5.3 [-4.0, 14.7], so the gain itself is shown only with the JSON reasoning-first reader.
- **The 18% on two-chain questions is partly this JSON prompt, not order alone:** a one-line answer without reasoning scores 48.7 on the same evidence, but it does not benefit from the repair set either (-4.0 [-10.7, 2.7]).
- **PairRepair again:** +5.9 (answer first) and +6.1 EM (reasoning first), computed from rounded EM, intervals to come. The gain is about the same with both answer orders; the interval of the difference is still to come.
- **Repair sets: +1.6 [0.1, 3.3] over one change, below attempt 3's own bar of +2.0. Not claimed.** Rule 2b was written with a lower bar by mistake; corrected in reports/ANSWER_ORDER_RULES.md.

## DROPPED method candidate: plain-first escalation (reports/PLAIN_FIRST.md)
Ask plain RAG first without forcing a format. Keep a short answer (<= 5 words); run the agent only when the answer is long. A long answer usually means hedging.
- Held-out half: EM 58.0 against 55.0 for always running the agent, +2.9 [1.6, 4.2]; contains +3.1 [1.9, 4.3]; agent needed for 38% of questions; paper-hardware time 2.7 s against 5.7 s.
- Same share of agent calls at random: EM about 47. Majority vote of three agent versions: 55.9.
- **Threat 1:** on "contains", plain RAG alone (66.2) beats both. The gain may only repair the unfair prompt.
- **Threat 2:** a related rule (trust a short plain answer over the agent) LOST 3 to 10 EM in Adaptive-RAG and the Liverpool project, where plain answers were forced to be short and plain evidence was weaker. One dataset, one model so far.
- **Prior work:** CaSel (2411.07858) already escalates from a weak to a strong model when an answer is verbose. Not found: using it to decide between plain RAG and an agent with the same model. PARTIALLY SUPPORTED, narrow.
- **Kill rule, fixed now:** on the user's own runs, plain-first must beat BOTH "agent always" and "plain evidence + agent prompt" on EM with 95% intervals above 0. If not, drop it.

Ideas tested and dropped the same day: stop when answers with and without documents agree (little gain; TASR, AB-RAG and DTR already do training-free stopping); fixing Adaptive-RAG's exact-match training labels (2 to 9% of labels change, router no better); voting between agent versions (+0.5 to +0.9).

## Rules
Do not delete or edit old work until it is not needed. No v2/fix/final files: edit the one source file and use git. Never tune on the test set, hard-code results or change the metric. Stop and report after each phase.

## Results that stand (details and limits in AUDIT.md section 4)
- Fresh-mode Ollama is repeatable (0.995); warm mode is not (0.825).
- Single-paragraph faults on MuSiQue leave the clean answer elsewhere in 94 / 91 / 6% of questions by hop.
- Simple search beats our cluster method; no room for a new search method at hop 3.
- arXiv 2606.21553: published scores re-computed for 10/10 systems; plain RAG and best agent reproduced with our own model within 1.3 EM (answer step only).

## Do not use
Hop-position "robustness" results, the size of the hop-3 dose-response, diagnoser accuracy at hops 1-2, Phase 0-2 tables (AUDIT.md section 5).

## Decisions
- 2026-12-26: six-phase plan adopted. Stages F2, A1 and H are on hold.
- 2026-12-26: AUDIT.md supersedes docs/CODE_AUDIT.md (its statement that scoring is correct is wrong for MuSiQue).
- NEXT_ACTION.md, MASTER_CONTEXT.md and README.md are kept as history; this file is the current state.

## Open questions
- Answer-quality ground truth for the final claim: "contains" is a stand-in; a small human-labelled HotpotQA set would be stronger.
- "3 seeds" is proposed as three disjoint question samples, because decoding is greedy.

## Next step
1. User runs python scripts/answer_order.py --part 2wiki --saved (exploration table), --part hotpot, then --part 2wiki --short --model llama3.1:8b, and pastes the reports.
2. After both: update reports/FINAL_REPORT.md and decide with the user between the paper and the next gap.
3. **User rule (2026-12-28):** keep searching for a new method until a real dead end; only then write the paper with the present results. Safeguards: a kill rule before every run, unused questions for every final test, every attempt counted and reported (list in reports/REPAIR_SET_PROPOSAL.md).
