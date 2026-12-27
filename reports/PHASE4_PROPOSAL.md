# Phase 4: three method ideas (2026-12-27, no model runs)

## What the errors say (explored half, 2,500 questions, released answers of arXiv 2606.21553)
| Best agent (hybrid) | Share of questions | EM |
|---|---|---|
| Bridge question, all gold evidence present | 48.4% | 67.5 |
| Bridge question, part of it missing | 30.0% | 32.5 |
| Comparison question, all gold evidence present | 19.1% | 61.7 |
- 81% (plain RAG) and 85% (agent) of the missing gold passages are one title link away from a passage already retrieved.
- Same question, same model, same prompt, nine systems: completing the evidence moves EM from 46.2 to 65.5, +19.3 [17.1, 21.4] (1,600 questions). Wrong to right 23.5%, right to wrong 4.2%, still wrong 30.3%. Observational: the systems differ in more than the one passage.
- The user's answer log was not uploaded, so released answers were used (90% identical to the user's agent answers).

## Idea 1 (RECOMMENDED): PairRepair, a repair stage for any RAG system's evidence
**Pipeline.** (1) Offline link index over the corpus: passage A links to B when A's text names B's title. No LLM. (2) Candidate pool: linked neighbours of the evidence a system already has, both directions. (3) Pair scorer: score each candidate TOGETHER with the passage that links to it, by how much of the question the two cover jointly; then a small trained ranker on top. (4) Budgeted swap with an abstain gate: at most 10 passages, one change, no change when the ranker is unsure. (5) Reader: the paper's own agent prompt, unchanged, for every system.
**Hypothesis.** One pair-scored passage raises EM of existing systems with the same prompt and the same passage limit.
**Pilot, retrieval only, full gold evidence in at most 10 passages (untrained rule):**
| Starting evidence | Before | BM25 fill | Link, scored alone | Link, scored as a pair |
|---|---|---|---|---|
| Plain RAG of the paper | 74.5 | 76.4 | - | 88.4 (+13.9 [12.5, 15.4]) |
| Best agent of the paper | 67.6 | 71.4 | - | 86.4 (+18.8 [17.2, 20.5]) |
| BM25, HotpotQA 1,000 | 73.8 | - | 81.7 | 86.7 (+12.9) |
| BM25, 2WikiMultiHopQA 1,000 | 40.1 | - | 51.5 | 67.0 (+26.9) |
| BM25, MuSiQue 1,000 | 15.5 | - | 18.7 | 21.3 (+5.8) |
Pair scoring also beat a simplified "spread over links" control on the first 500 of each set (86.4/84.2, 69.0/58.2, 22.4/20.4). That control is my stand-in, not the released NeuroGraphDB.
Training the ranker adds little on plain RAG (88.4) and the agent (87.2) but a lot on the weak question-only search (52.3 -> 78.0 rule, 88.0 trained). Rare-name links in place of titles helped MuSiQue slightly (23.6) and hurt the other two; dropped as default.
**Expected answer gain.** coverage gain x 19.3: about +2.7 EM (plain) and +3.6 EM (agent). A projection, not a result.
**Closest prior work.** Link graph without LLM: NeuroGraphDB (GitHub). Scoring passage chains together: SHREK 2611.35414 (cross-encoder over an LLM-built graph). Stage added after existing RAG systems: PAGE-RAG 2608.29753 (cannot add facts outside the upstream pool). Fixed-budget repair with LLM calls: SEAL-RAG 2512.10787, AdaGATE 2605.05245. Bridge-conditioned: BridgeRAG 2604.03384 (3 LLM calls), GBR 2612.06892 (1 call, fixed pool).
**Novelty: PARTIALLY SUPPORTED, narrow.** Not found: an LLM-free stage that brings in passages from OUTSIDE a system's own results, scores them as pairs, and is tested as a repair on several published systems with one shared answer prompt. Each part alone exists.
**Threats.** The agent holds 8.3 passages on average, so for it the change is usually one ADDED passage; the BM25-fill control has the same size and must be beaten. HotpotQA and 2Wiki were built from Wikipedia links, so title links suit them; weak on MuSiQue; the corpus is 46,319 passages, not all of Wikipedia; NeuroGraphDB reports a 12.4-point retrieval lead turning into about 2 EM points.

**Cheapest test (Phase 5).** The same 1,500 held-out questions; the rule has never touched them. New answers only: repaired plain and repaired agent evidence (3,000 calls), plus two controls on the first 500 (BM25 fill, link scored alone; both systems, 2,000 calls). About 5,000 calls at 4.3 s, about 6 hours. Baseline answers already exist in the user's log.
**Fixed decision rules.**
- SURVIVES: EM gain of repaired over original agent evidence, same prompt, 95% interval above 0 AND point gain at least +2.0; and the plain RAG gain is above 0 as a point estimate.
- KILLED: agent gain interval includes 0, or gain below +2.0.
- The pair-scoring part is claimed only if pair scoring beats link-scored-alone on full-evidence coverage of the held-out questions, interval above 0.
- Main version = untrained rule. The trained ranker is a second version, trained on the explored half only, and is claimed only if it beats the rule.
Then, if it survives: 2WikiMultiHopQA and MuSiQue, NeuroGraphDB and one LLM-based repair as baselines, and a second model.

## Idea 2: chain-first reading
**Hypothesis.** With full evidence present, 30% of the cases above stay wrong because the reader meets ten loose passages; giving it the best linked pair first, and asking for the bridge fact before the answer, recovers some.
**Closest prior work.** NeocorRAG 2604.27852 (evidence chains, "recall conversion"), 2610.21184. **Cheapest test.** 500 questions x 2 calls, about 1 hour. **Kill.** EM gain interval includes 0. **Weakness.** Closer to a prompt change than an architecture; part of the 30% is label noise and near-misses ("novelists" against "novelist").

## Idea 3: rival-evidence judge
**Hypothesis.** Two searches (whole question, sub-questions) disagree on 30.6% of questions; retrieving extra evidence for each rival answer and judging them side by side recovers part of the gap between 55.0 and the 60.4 ceiling.
**Closest prior work.** Return or Revise 2609.30087, RASER 2606.02488 (trained selectors). **Cheapest test.** 500 questions x 3 calls, about 2 hours. **Kill.** Not above the agent, or not above majority voting (earlier +0.5 to +0.9). **Weakness.** Crowded, small ceiling, most expensive per question.

## Recommendation
Idea 1. Largest measured cause, strongest pilot, no added LLM calls, and it applies to other papers' systems directly. If it survives, Idea 2 becomes its reader module and an ablation row, not a separate paper.

## Amendment, 2026-12-27, written BEFORE any model answer to repaired evidence existed
1. **Main version = pair rule WITH the gap check** (change only if the new pair covers more of the question than the best linked pair already held). The always-change rule becomes an ablation. Reason: on explored-half questions with complete evidence the always-change rule adds unrelated passages. Bar unchanged: agent at least +2.0 EM, interval above 0, plain RAG above 0.
2. **Trained ranker** = logistic regression, gate 0.2 (better than trees and chosen on the explored half). It is judged on the same bar with a 97.5% interval, because it is a second chance to succeed.
3. **Correction to the pilot table.** The pilot cut evidence of 11 to 20 passages down to 10 (5% of the agent's prompts). Now a change never touches more than one passage. The last passage leaves, never the new passage's partner.
4. New passages go last, with title only (no relevance score), in every arm. The Phase 3 control found no effect of missing scores: +0.0 [-2.0, 2.0].
5. Added checks: a ceiling (missing gold inserted) and 400 Phase 3 prompts asked again to measure drift of the model server.
