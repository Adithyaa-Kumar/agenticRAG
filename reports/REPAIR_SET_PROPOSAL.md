# Proposal: diagnose each chain, then repair the set (2026-12-28, KILLED at stage 1)

**Origin.** The first idea of this project (fault diagnosis plus repair sets), rebuilt on real missing evidence and human gold labels. No injected faults, no LLM labels: the two things that broke the first version.

**Missed point.** Two facts were in our own data:
1. The gap signal inside PairRepair tells incomplete evidence from complete evidence. AUC 0.90 (plain RAG) and 0.89 (agent) on 1,500 HotpotQA questions; the model's own answer log-probability gives 0.65 and 0.59. With BM25: 2WikiMultiHopQA 0.80 and 0.82, MuSiQue 0.69.
2. PairRepair fails on bridge-comparison questions because 80% of the incomplete ones miss exactly TWO passages, one per chain, and it makes one change. In 97% all missing passages are one link away.

**Method.**
1. Diagnose per entity: for every passage named in the question, compare its best linked partner already held with its best linked partner in the corpus. A positive gap marks that chain as broken.
2. Repair set: one change per broken chain, at most 3, never dropping an anchor or a new partner, still 10 passages.
3. No named passage or no broken chain: fall back to the present PairRepair.
4. Same reader, same prompt, no LLM call, nothing trained.

**Pilot (evidence only, BM25 start, first version of the rule, no tuning).** Full gold evidence, %:
| Set | Before | One change | Repair set | Set minus one |
|---|---|---|---|---|
| 2Wiki, first 500 | 41.8 | 67.8 | 82.8 | +15.0 [12.0, 18.2] |
| 2Wiki, second 500 | 40.0 | 60.8 | 78.4 | +17.6 [14.4, 21.0] |
| of these, bridge-comparison | 1.8 / 0.8 | 7.1 / 5.7 | 70.8 / 73.8 | |
| MuSiQue, first 500 | 16.8 | 22.8 | 23.2 | +0.4 [-0.4, 1.2] |
| HotpotQA explored, plain / agent | 74.5 / 67.6 | 88.7 / 86.3 | 88.6 / 86.3 | -0.1 / +0.0 |

**Hypothesis.** Per-chain diagnosis and a repair set raise EM over one change on questions with two parallel chains, without harm elsewhere.

**Closest prior work.** D2R-RAG 2606.29377 (diagnoses the whole question, one corrective action); StepGap 2605.24733 (step-level gaps, NLI and LLM); BridgeRAG 2604.03384 (parallel chains, 3 LLM calls); SFR 2612.02064 (LLM-free, one pass, no working gate). Not found: LLM-free diagnosis per chain that decides how many repairs to make. PARTIALLY SUPPORTED. Checked before stage 1 through page summaries: BridgeRAG uses one bridge passage, no diagnosis, a fixed number of passages and 3 LLM calls, and names several bridges as future work; StepGap checks reasoning steps with LLM calls and does not fetch evidence. GRASP 2611.19441 (a trained stopping gate on graph paths) was seen in search results only.

**Main risk.** Better evidence may not become better answers. On 2Wiki inference questions one change improved the evidence (BM25 start) but EM moved by only +0.9. A 7B model must combine four passages here.

**Tests, rules fixed now.**
- Stage 1, cheap kill test: the bridge-comparison questions of the used 2Wiki set (235), hybrid start, qwen2.5:7b, about 235 new calls, about 20 minutes. KILLED if repair set minus one change is below +5 EM or its 95% interval includes 0. This set is exploration, not the final result.
- Stage 2, only if stage 1 passes: fresh 2Wiki questions that no part of this project has scored (468), and the 1,000 held-out HotpotQA questions never used for answers. PASS if the repair set beats one change on fresh 2Wiki with a 95% interval above 0 and a gain of at least +2.0, and is not worse than -1.0 on HotpotQA.
- MuSiQue is reported, no gain expected.
- **Search rule (user decision, 2026-12-28; replaces "one attempt only").** If this idea is killed, the search for a new method goes on. The paper with the present results is written only when we reach a dead end.
- **Safeguards that come with it.** Every idea gets its own hypothesis and kill rule before its run. Each final test uses questions no earlier idea was scored on. Every attempt is counted below and reported in the paper, failed ones included. A killed idea is not brought back with a changed threshold.

| Attempt | Idea | Result |
|---|---|---|
| 1 | Plain-first escalation | dropped |
| 2 | PairRepair | passed on HotpotQA and 2Wiki, failed on MuSiQue |
| 3 | Repair sets | **KILLED** at stage 1: EM -2.1 [-6.0, 1.7] against one change, although full evidence rose from 9.4% to 73.9% |
| 4 | Answer order hides evidence gains (reports/CHAIN_READER_RULES.md, reports/ANSWER_ORDER_RULES.md) | stage 1 SUPPORTED: +13.2 [5.6, 20.9]; final test on unused questions: two-chain PASS +15.3 [5.3, 25.3], all questions FAIL +1.1 [-1.6, 3.8]; second model llama3.1:8b FAIL, two-chain +8.0 [0.0, 16.0] against a bar of +10. **Finding limited to one model** |
| 3, second look | Repair sets with a reasoning-first reader, unused questions | +7.7 [5.3, 10.3] against the original evidence, but +1.6 [0.1, 3.3] against one change: below the bar of +2.0 set for attempt 3. Not claimed |
| 4b | Output built from the chains | **KILLED** at stage 1: -8.1 [-15.4, -0.9] against plain reasoning-first |
