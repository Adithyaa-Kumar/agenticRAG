# STATE (read first in every session)
Updated 2026-12-29, night. The long version with every phase, table and limit is reports/STATE_HISTORY.md.

**Goal.** One credible AI/ML paper: a reproduced baseline, honest benchmark numbers, and at least one method that finds or improves something in the relevant existing papers (user, 2026-12-26). A negative result is acceptable; a false positive is not.

**Phase.** Six phases done; 78 of 78 results reproduced on the laptop. Attempt 4: both final tests with qwen2.5:7b done. **Waiting for the second model (llama3.1:8b, --short).**

## What stands
All with qwen2.5:7b unless noted. EM change with 95% interval over questions.

### 1. Reproduction and the unfair comparison (arXiv 2606.21553, HotpotQA)
- Reproduced within 1.3 EM on 1,500 questions (answer step only; the paper's retrieved passages were reused).
- The paper's gain of the best agent over plain RAG is mostly the answer prompt: prompt +13.8 [11.5, 16.1], agent's evidence -0.7 [-2.7, 1.2].
- **Checked again on 998 other questions with both answer orders (2026-12-29):** agent's evidence -2.6 [-4.9, -0.3] with answer first, -0.5 [-3.0, 2.2] with reasoning first. **No gain from the agent's evidence with either order.** "HURTS" is printed for answer first only; the first 1,500 questions did not show harm, so harm is not claimed.
- The answer order alone makes no visible difference on HotpotQA: -1.0 [-3.1, 1.0] and +1.1 [-1.1, 3.3].

### 2. The method: PairRepair (no LLM call, at most one passage changed)
| Questions | Start | Reader | EM change |
|---|---|---|---|
| HotpotQA, 1,500 | paper's best agent | answer first | +5.5 [4.3, 6.8] |
| HotpotQA, 1,500 | plain RAG | answer first | +4.6 [3.4, 5.9] |
| HotpotQA, 998 others | plain RAG | answer first | +6.5 [5.0, 8.1] |
| HotpotQA, 998 others | plain RAG | reasoning first | +6.8 [5.1, 8.5] |
| 2Wiki, 987 | hybrid search | answer first | +6.6 [4.9, 8.4] |
| 2Wiki, 736 others | hybrid search | both | +5.9 and +6.1 from rounded EM; run --part 2wiki --saved for the intervals |
| 2Wiki, 987, llama3.1:8b | hybrid search | answer first | +3.4 [1.8, 5.1] |
| MuSiQue, 1,000 | hybrid search | answer first | +1.6 [0.4, 2.8], below the bar: FAIL |
| MuSiQue, 1,000, llama3.1:8b | hybrid search | answer first | -0.2 [-1.2, 0.8]: FAIL |
- On the 998 questions the gain does not visibly depend on the answer order: change +0.3 [-1.2, 1.8].
- Plain RAG with PairRepair scored 64.4 and 63.7 there; the paper's best agent 55.3 and 56.4 (difference chosen after the run, no interval).

### 3. The finding on two-chain questions (2Wiki, 150 unused questions)
- Better evidence is worth -2.7 [-7.3, 2.0] with answer first and +12.7 [4.0, 21.3] with reasoning first; difference +15.3 [5.3, 25.3]. PASS.
- On all 736 questions +1.1 [-1.6, 3.8]: FAIL. Only two-chain questions may be named. Part of the low score comes from the paper's JSON prompt (a one-line answer scores 48.7 against 18.0).

## Main threats
- Small corpora, all built from benchmark questions (HotpotQA 46,319 passages; 2Wiki 6,119 and 8,763; MuSiQue 11,656). All of Wikipedia is NOT tested.
- Novelty of the method is narrow: SFR 2612.02064, KNIT 2612.30020, Title Anchors 2612.36692. No comparison with their code. Do not claim "first".
- IRCoT (2212.10509, Table 4) already crossed retrieval with the reader prompt; its direction is the opposite of finding 3.
- Exact match only; no human check of answers.
- The held-out HotpotQA questions had been used for evidence scores before, not for answers.

## Dropped or killed (all must be reported)
Plain-first escalation; repair sets (+1.6 [0.1, 3.3] over one change, bar +2.0; first test -2.1); chain-built output (-8.1); see the table in reports/REPAIR_SET_PROPOSAL.md. Corrections that the report must state: reports/STATE_HISTORY.md.

## Rules
Do not delete or edit old work until it is not needed. No v2/fix/final files: edit the one source file and use git. Never tune on the test set, hard-code results or change the metric. Stop and report after each phase. A kill rule before every run, unused questions for every final test, every attempt counted.
**User rule (2026-12-28):** keep searching for a new method until a real dead end; only then write the paper with the present results.

## Next step
1. User runs python scripts/answer_order.py --part 2wiki --short --model llama3.1:8b, and --part 2wiki --saved for the breakdown, and pastes both.
2. Then update reports/FINAL_REPORT.md. Proposed after that (needs the user's approval): test PairRepair with a Wikipedia-scale corpus, evidence only first, because the small corpus is the main threat.
