# A second published agent study, with the same number of passages (rules fixed 2026-12-30, before plain RAG with more passages was scored in any form)

**Study.** V. Saravanan, "Agentic Multi-Hop RAG", MSc dissertation, University of Liverpool, code and answer logs under MIT licence, commit 645f69f93f524cb30b30849f87e7538514e0c63c. 1,000 questions of the HotpotQA validation split. This project has used only the training split of HotpotQA, so all questions are new to us, and PairRepair was never adjusted on them.
**Why this study.** All its systems share one answer prompt, so the prompt cannot explain its agent's gain (+5.4 EM, gpt-4o-mini). But plain RAG reads 5 passages and the agent 9.7 on average. The number of passages is not separated from the choice of passages.

**Question 1.** Does the agent still gain when plain RAG reads, for each question, exactly as many different passages as the agent did?
**Question 2.** Does PairRepair, unchanged, improve plain RAG here too, with no model call and the number of passages kept equal?

**Rebuilt search.** Their recipe: 66,581 articles, 100-word pieces with 20 words of overlap, all-MiniLM-L6-v2, cosine. Plain RAG with n passages = their 5 saved passages, then our next ones.
**Guards, all must hold, else NOT VALID.** (a) 7,405 questions, 66,581 articles and 91,350 pieces, as they state. (b) Our top 5 contains at least 90% of their saved top 5. (c) With our reader the agent beats plain RAG with 5 passages (95% interval above 0); without a gain there is nothing to explain.
**Reader.** qwen2.5:7b, their answer prompt word for word, temperature 0. Theirs was gpt-4o-mini, so our numbers are not a reproduction of theirs.
**Arms.** plain 5; agent; plain n; plain n + PairRepair; agent + PairRepair. PairRepair always exchanges one passage here and never adds one, so all arms after the first have equal size.

**Verdicts, 1,000 questions, EM, 95% interval.**
- V1, agent minus plain n: EXPLAINED BY THE NUMBER OF PASSAGES if the upper end is below +2.0; REAL GAIN if the lower end is above 0; REAL BUT SMALL if both hold; otherwise UNDECIDED.
- V2, plain n + PairRepair minus plain n: PASS at +2.0 or more with the interval above 0, else FAIL.
- V3, plain n + PairRepair minus agent: BETTER, WORSE or NO DIFFERENCE SHOWN, by the interval.
The main system (their full agent) decides. Their best system (two fixed searches) is a second, separate test with the same rules; if it is run, it is reported whatever it shows. The third is reported as evidence only.

**What each outcome means for the paper.** V1 explained: a second study, another author, another cause; our claim becomes "check prompt and number of passages before crediting the agent". V1 real gain: the claim about agents is limited to the first study and this one is reported as the counter-example.

**Seen before these rules were fixed.** Their released scores; that the agent gains +0.3 where it read at most 5 passages (mostly the same code path, so no evidence); complete evidence of their four systems on 295 questions with known gold articles (29.2, 57.3, 51.5 and 45.4%); that PairRepair works on 100-word pieces of the first study's used questions (+14.3 points, whole introductions +14.6). Not seen: any plain RAG result with more than 5 passages here.
