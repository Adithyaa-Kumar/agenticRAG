# Wider test of PairRepair: rules fixed 2026-12-27, before any answer on these sets

**Question.** Does the gain found on HotpotQA (+5.5 EM on the agent, +4.6 on plain RAG) hold on other datasets, against a stronger competitor, and with another model?

**Frozen.** PairRepair is the exact version that passed Phase 5: links, pair score, gap check, one change, limit 10, same reader prompt. Nothing is tuned on these sets.

**Data.** 2WikiMultiHopQA (1,000 questions, 6,119 passages) and MuSiQue (1,000 questions, 11,656 passages), the sets released with HippoRAG, commit d5c8329. Accepted answers include the published aliases.

**Start.** Hybrid search: BM25 plus nomic-embed-text, reciprocal rank fusion (constant 60), top 10. BM25 alone is reported for evidence only.

**Arms.** Original; PairRepair; a KNIT-like baseline; on the first 500 questions also the next search result and a ceiling with the missing gold inserted.
The KNIT-like baseline is my simplification of the graph stage of arXiv 2612.30020: it chooses 10 of the search's own top 30 by relevance, links and joint question coverage. It uses title links in place of KNIT's LLM-built graph and has no LLM call. Its two weights were tuned on 500 HotpotQA questions (full evidence 75.2 -> 84.2, best possible 86.8). Results against it are not results against KNIT itself.

**Verdicts (qwen2.5:7b, per dataset).** PASS if the EM change of PairRepair has a 95% interval above 0 AND is at least +2.0. Otherwise FAIL.
- Both pass: GENERAL to both sets.
- One passes: the claim is limited to that kind of data.
- None: the method is a HotpotQA result only, and the paper must say so.
**Against the KNIT-like baseline.** Better, worse, or no difference shown, by the 95% interval. If worse on both sets, PairRepair is not offered as the better method.
**Second model.** Same bar, before and after only (--short). It must pass on every set the first model passes for the claim "holds across models".

**What was already known when these rules were written.** Evidence numbers with BM25 as the start: 2WikiMultiHopQA 40.9 -> 64.3 (best possible inside the top 30: 48.1); MuSiQue 16.5 -> 22.2 (28.3). Earlier pilots used both sets for evidence only. No answers were seen. Expectation: 2WikiMultiHopQA passes; MuSiQue probably fails, because one repair cannot complete 3- and 4-hop questions.

**Not covered.** News or other text without entity titles: MultiHop-RAG's data files are not in its GitHub repository and could not be fetched here. Title links gave no help on news in arXiv 2612.36692, so the claim stays limited to titled corpora. Full Wikipedia is not covered either.

## Amendment, 2026-12-28, second model only, written before any llama3.1:8b score was seen
The llama3.1:8b run stopped twice on a 10-minute timeout, five tries in a row. Likely cause: the model never ends its JSON; the script had no answer limit. Now every answer is limited to 1,024 tokens (the longest of 6,500 qwen2.5:7b answers in Phase 3 was 178). An answer without a complete JSON object at the limit is empty and scored as wrong, in both arms alike, and counted per arm in the report. llama answers finished before this change are kept if they are within the limit. The qwen2.5:7b results are unchanged. The bar is unchanged.
