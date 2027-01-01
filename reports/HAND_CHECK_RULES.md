# Hand check of 100 answers (rules fixed 2026-12-31, before the sample was drawn)
**Why.** The first study's gain is mostly the answer prompt: +13.8 EM on the same evidence. Exact match counts "The answer is Paris." as wrong. How much of the 13.8 points is better answers, and how much is only their form?

**Sample.** Phase 3, first study, 1,500 questions, plain RAG's evidence, qwen2.5:7b. Two prompts: the plain one and the agent's. From each: 45 answers that exact match calls wrong and 5 it calls right. 100 different questions, random with seed 0, mixed order. The sheet names neither the prompt nor the score. The form of an answer (sentence or short phrase) can still give the prompt away; the paper must say so.

**Marks.** correct = the answer gives the reference answer in other words, form or detail, and nothing that contradicts it. wrong = anything else, also a refusal, or several answers without choosing. unsure = you cannot tell. Judge against the reference answer only, without looking anything up.

**Calculation.** Corrected accuracy of a prompt = EM x share of "right" answers marked correct + (1 - EM) x share of "wrong" answers marked correct. Unsure counts as wrong; the value with unsure as correct is shown too. 95% interval by bootstrap inside the four groups, with the 1,500 questions resampled as well.
**Reported:** corrected accuracy of both prompts and their difference. NO REAL GAIN SHOWN if the interval of the corrected difference includes 0; REAL GAIN if it is above 0; REAL LOSS if below 0. "Includes 0" is not proof that there is no gain: with 100 answers the interval is about 9 points wide on each side.
**Prediction.** Of the "wrong" answers 35 to 50% are correct with the plain prompt and 10 to 25% with the agent's; corrected difference -5 to +8.

## Addition for two markers (2027-01-01, after both files arrived, before any mark was read)
Two people marked separate copies. Each file is scored alone by the rules above. The verdict of the paper uses both: an answer counts as correct only if both marked it correct. Also shown: correct if at least one did. Agreement: share of equal marks and Cohen's kappa over the three marks. If the two single verdicts differ, the paper says so.

**Cancelled the same day, unused:** the two files were made by ChatGPT and Gemini, not by people (told by the user). They are not scored and not part of any result. The sheet marked by the user himself is scored by the original rules for one marker.
