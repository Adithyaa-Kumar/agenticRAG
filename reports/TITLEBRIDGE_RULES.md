# PairRepair against TitleBridge (arXiv 2612.45681), evidence only. Fixed 2026-12-31 before any number was seen
Data: the three authors' sets of HippoRAG (1,000 questions each, all-MiniLM) and the explored half of the first study (BM25 start). All questions were used before, so this is a comparison on used data, not a final test. No answers are made.
Start: the same search result for both, 0.75 dense + 0.25 BM25 inside the dense top 100 (their setting); BM25 alone in the first study's collection. Same number of passages at the end, 10 and 5 (5 is our use of their method, not theirs).
TitleBridge: their fixed settings (3 seeds, at most 10 added pages, weight 20, 2 places). PairRepair: frozen, one exchange.
Measure: all gold articles held, paired bootstrap, 95%.
Guard: our version of TitleBridge must give the same list as the authors' package on at least 99% of the questions checked; otherwise the authors' package is the result.
Verdict for each set and size, PairRepair minus TitleBridge: interval above 0 BETTER, below 0 WORSE, else NO DIFFERENCE SHOWN. All eight are reported.
Prediction: 10 passages: 2Wiki BETTER, HotpotQA no difference to BETTER, MuSiQue WORSE or no difference.

# Part 2: larger collections (fixed 2026-12-31, before any number of TitleBridge in them; seen before: part 1, and all results without TitleBridge)
Script: scripts/title_bridge.py. Evidence only, no model. Both methods frozen, no setting may change after this line.

**Setting S, second agent study.** Its 1,000 questions and 91,350 pieces of 100 words. Start for both methods: their hybrid search, 0.75 dense (all-MiniLM, as in that study) + 0.25 BM25 inside the dense top 100, one piece per article. Every arm has as many passages as the full agent read; also with 5.
**Setting W, all of Wikipedia.** 5,233,329 introductions, the 1,000 HotpotQA questions of part B. Start: BM25 over all of Wikipedia, top 10, pool top 100. No dense search exists at this size, so TitleBridge gets BM25 scores only. Its title index holds every title of the snapshot, short and common ones too, because its rule has no filter for them.
Differences from its paper: pieces of 100 words; no dense part in W; 5 and 9.7 passages in S.

**Verdicts, complete evidence, paired bootstrap, 95%.** BETTER, WORSE or NO DIFFERENCE SHOWN; all are reported.
- B1. S, size of the full agent: PairRepair minus TitleBridge.
- B2. S, 5 passages: the same.
- B3. W, 10 passages: the same.
- B4. S, size of the full agent: TitleBridge minus the full agent.
Shown without a verdict: PairRepair after TitleBridge (up to three passages changed), plain RAG + PairRepair as reported before.

**Guards.** Our TitleBridge equals the authors' released package on made-up collections and on the three sets of part 1 (workspace). In S, the values of plain RAG, full agent and plain RAG + PairRepair must equal the earlier report (37.1, 45.6, 68.2). In W, the start must be the saved start of the earlier run for at least 99% of the questions, and its value 38.3 -> 57.4.

**Predictions.** B1 0 to +5; B2 +5 to +12, BETTER; B3 +3 to +12, BETTER (common words are titles in all of Wikipedia, and TitleBridge has no filter for them); B4 +10 to +20, BETTER.

**What each outcome means.** B3 BETTER: pair scoring holds at full scale where the closest method loses, a real difference between the two. B3 WORSE: TitleBridge is the better link step at scale too, and PairRepair is only the tool of the study. In no case is "better than TitleBridge" written without the 2Wiki loss of part 1.
