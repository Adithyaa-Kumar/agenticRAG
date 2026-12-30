# Does the Wikipedia-scale evidence gain reach the answers? (rules fixed 2026-12-30, before any answer or ablation was seen)

**What is known.** Evidence only, 5,233,329 passages (reports/WIKI_SCALE.md): complete evidence +9.0 (plain RAG), +10.4 (best agent), +19.1 (search over all of Wikipedia). All three passed.

**Test.** The same questions, the same frozen PairRepair, qwen2.5:7b, the paper's agent prompt with answer first (the main reader of Phase 5), temperature 0. Original evidence against repaired evidence.
- B. BM25 over all of Wikipedia, top 10, 1,000 questions. The realistic case.
- A. The paper's plain RAG and best agent, 2,500 questions each.
Questions whose original prompt is too long for the model's window are left out for both sides. A repair that would not fit is not made; both are counted. Saved answers to an identical prompt are reused.

**Bars, each of B, A plain, A agent:** EM +2.0 or more, 95% interval above 0 (the bar of Phase 5).
**Expected from Phase 5** (about 0.32 EM per point of completed evidence): B about +6, A plain about +2.9, A agent about +3.3. Written down so that a shortfall is visible.

| Outcome | What it means |
|---|---|
| All pass | PairRepair is the paper's main method, with Wikipedia-scale evidence and answers. |
| B passes, one of A fails | Claimed for plain search over Wikipedia; the A result is reported as failed. |
| B fails | More evidence does not reach the answers at scale. PairRepair is reported as an evidence method only. |

**Ablation at full scale, evidence only.** C. Pair scoring: the best pair against the best single linked passage, both always changing one passage. PASS if the difference is above 0 with its 95% interval in part B. If it fails, the paper may not present pair scoring as the reason the method scales. The gap check is reported without a bar.

**Known limits.** One model. The questions were scored before with this method on the small corpus (Phase 3 sample) or with other evidence, so this tests the same method under harder conditions; it is not a fresh sample. HotpotQA questions were written from linked introductions of this snapshot.

**Seen before this rule was fixed or while testing the script:** pair against single scoring on the small corpus only (Phase 5; repeated in the workspace: +9.4, +7.9 and, with BM25 start, +10.1 [8.0, 12.2] points of complete evidence). Nothing at Wikipedia scale.

## Result, qwen2.5:7b (2026-12-30, reports/WIKI_ANSWERS_qwen2.5_7b.md)
| Setting | Questions | Complete evidence | EM | EM gain | Verdict |
|---|---|---|---|---|---|
| B. BM25 over all of Wikipedia | 1,000 | 38.3 -> 57.4 | 44.4 -> 52.6 | +8.2 [6.3, 10.1] | PASS |
| A. plain RAG | 2,500 | 74.7 -> 83.7 | 57.7 -> 61.3 | +3.6 [2.6, 4.5] | PASS |
| A. best agent | 2,497 | 68.5 -> 78.9 | 56.2 -> 60.0 | +3.8 [3.0, 4.8] | PASS |
| C. pair against single scoring, part B, evidence | 1,000 | 47.6 -> 57.5 | - | +9.9 [7.4, 12.3] | PASS |

Expected were about +6, +2.9 and +3.3. The gain comes from the questions whose evidence the repair completed (EM 29.1 -> 67.9 in B). **The gap check adds nothing at this scale** (-0.1 [-0.7, 0.5], +0.6 [0.3, 0.9], -0.1 [-0.4, 0.2]): it may not be presented as a reason for the gain. Repairs of evidence that was already complete cost 0.2 to 2.1 EM on those questions (no interval computed).

## Second model, llama3.1:8b, part B only (rule fixed 2026-12-30 before its run)
Same 1,000 questions, same passages, same prompt. Bar unchanged: EM +2.0 or more, interval above 0. FAIL means that the answer gain at Wikipedia scale is claimed for qwen2.5:7b only.
