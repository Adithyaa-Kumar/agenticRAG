# Attempt 4: answering first hides the value of better evidence (rules fixed 2026-12-28, before the run)

**Why.** Attempt 3 (repair sets) was killed: full evidence rose from 9.4% to 73.9%, EM went from 18.8 to 16.7. Two facts point at the reader:
- About 19% EM is below blind guessing (about 47%) on these questions, so most wrong answers cannot be the other option.
- The paper's prompt asks for the answer first and the reasoning after it. On HotpotQA with full evidence, about 12% of all questions have a wrong answer while the gold answer stands in the model's own reasoning (string match, so an upper estimate).

**Hypothesis A.** With an answer-first reader, better evidence brings little; with a reasoning-first reader the same evidence brings a lot. If so, studies that measure retrieval or agents with an answer-first prompt can underestimate them.
**Hypothesis B (method).** An output structure built from the diagnosed chains (one field per chain, then the comparison, then the answer) beats plain reasoning-first. No extra LLM call.

**Known already.** Reasoning-first beats answer-first in general, most in small models (arXiv 2610.12056, seen as a search result; the page could not be opened). That alone is NOT our claim. Not found: the interaction between evidence quality and answer order in RAG. arXiv 2612.35738 concludes that most benchmark questions no longer measure retrieval quality, with an answer-first prompt; no reasoning-first run was found in the part of the page that could be read. SupportChain 2611.28519 builds hop notes with 3.5 to 16.9 LLM calls per question and does not compare the two orders.

**Stage 1 (exploration set, 234 bridge-comparison questions, qwen2.5:7b, about 800 calls, about 75 minutes).**
- A is SUPPORTED if (gain of the repair set with reasoning first) minus (its gain with answer first) is at least +10 EM with a 95% interval above 0, AND the gain with reasoning first is at least +5 with an interval above 0.
- B SURVIVES if the chain reader beats reasoning-first on the same evidence by at least +5 EM with an interval above 0.
- If reasoning-first only lifts every row by the same amount, that is the known effect: A is killed.
**Stage 2, only for what passes.** The 468 fresh 2WikiMultiHopQA questions (all types) and the 1,000 unused HotpotQA questions, a second model, and the agent paper's plain-against-agent comparison again with reasoning first. Rules to be written before that run.

**This does not revive attempt 3.** Its verdict stands for the reader it was tested with. The repair set is used here only as "better evidence".
