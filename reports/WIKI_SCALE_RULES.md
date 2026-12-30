# PairRepair against all of Wikipedia: evidence only (rules fixed 2026-12-30, before the data was downloaded)

**Question.** Every corpus so far was built from benchmark questions (at most 46,319 passages), so a linked passage is more likely to be gold than in real use. Does the repair survive when it must choose among every article?

**Corpus.** The introductions of all English Wikipedia articles in the HotpotQA snapshot of October 2017, 5,233,329 passages (BEIR release, CC BY-SA 4.0). About 113 times the present corpus.

**Method.** PairRepair, main version, frozen: same link rule, same hub limit (60), same pair score, same gap check, one change, at most max(10, original size) passages. No parameter is changed for the larger corpus. No LLM call.

**Parts.**
- A. Start from the evidence that the paper's plain RAG and best agent really used (2,500 held-out questions). Only the repair sees all of Wikipedia. The start is as easy as before, the choice is much harder.
- B. Start from BM25 over all of Wikipedia, top 10 (1,000 held-out questions, those outside the Phase 3 samples). Both the start and the choice are at full scale. This is the realistic case, with keyword search only: embedding 5 million passages is not feasible on this laptop.

**Control.** The next BM25 passage over all of Wikipedia, always one change.

**Pass mark, each of A plain, A agent and B:** share of questions with all gold evidence up by at least **+6.5 points**, 95% interval above 0, and the interval of PairRepair minus the control above 0.
Why 6.5: in Phase 5 each point of completed evidence was worth about 0.32 EM (14.6 -> 4.6 and 16.9 -> 5.5), so 6.5 points is what +2.0 EM, the project's bar for answers, needs.

| Outcome | What it means |
|---|---|
| All three pass | The small-corpus threat is answered for the evidence. Next: answers on the same questions. |
| A passes, B fails | The repair scales, but only from a good start. Claimed that way. |
| A fails | The gain depends on small corpora. The paper must say so, and PairRepair is not claimed for real use. |

**Known limits.** The held-out questions were scored before on evidence with the small corpus; the method is frozen, so this is a harder test of the same method, not a new idea. HotpotQA questions were written from linked introductions of this snapshot, which still favours link following. Titles needed as gold but absent from the snapshot count as not found; their share is printed.

## Checked before the run (2026-12-30, no result on Wikipedia seen)
- On the paper's own 46,319 passages the disk version gives the same result as scripts/pair_repair.py in 4,998 of 5,000 cases. The differences come from 35 titles that the paper's corpus holds twice and from titles written with "&amp;", which the disk version reads as "&".
- That same run gives part B on the small corpus: 66.3 -> 83.4, gain +17.1 [14.7, 19.6]. It is the number to compare part B on Wikipedia with.
