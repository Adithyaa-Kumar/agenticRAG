# Title Anchors in the collection of the second agent study (rules fixed 2026-12-31, before any walk was computed in this collection)

**Why.** PairRepair beats that study's agents. A reviewer will ask whether the closest published method without a language model, Title Anchors (arXiv 2612.36692), beats them by more. This is the one test added after the freeze of experiments, because the evidence check on 2Wiki showed that Title Anchors is stronger than PairRepair there.

**Setting.** The study's 1,000 questions, 91,350 passages of 100 words, its search (all-MiniLM-L6-v2), its answer prompt, qwen2.5:7b, temperature 0. For each question every arm has as many passages as the full agent read. Arms: plain RAG, full agent, Title Anchors, each without and with PairRepair (exchange only). The four arms without Title Anchors were answered before and are reused.
**Title Anchors here.** The authors' primary settings: names from spaCy en_core_web_sm in "title, new line, text", without dates and numbers; title anchor weight 30 to every passage whose title is the name; three best dense passages as seeds, softmax with temperature 0.05; 0.1 on question names; damping 0.7; 30 iterations.
**Differences from the paper.** Passages are pieces of 100 words, so an article has several pieces and the anchor of a name goes to all of them. The search sees the text without the title, as in that study, for every arm.

**Verdicts, EM, 95% interval, 1,000 questions.**
- A1. Title Anchors minus the full agent: BETTER, WORSE or NO DIFFERENCE SHOWN.
- A2. Plain RAG + PairRepair minus Title Anchors: BETTER, WORSE or NO DIFFERENCE SHOWN.
- A3. PairRepair on top of Title Anchors: PASS at +2.0 or more with the interval above 0, else FAIL.
All three are reported whatever they show. Complete evidence is also shown at the size of their best system and at 5 passages, without answers.

**What each outcome means.** A2 BETTER: PairRepair is the stronger method in this collection, and only there. A2 WORSE: Title Anchors is the stronger retriever and the paper says so. A3 PASS: PairRepair is useful even after the closest method. A3 FAIL: "improves any system" may not be written.

**Seen before these rules.**
- All answers of the four arms without Title Anchors.
- Corrected walk on the authors' own question sets in the workspace with all-MiniLM-L6-v2, evidence only, top 10. HotpotQA (9,811 passages): dense 63.9, dense + PairRepair 84.2, walk 82.4, walk + PairRepair 89.8 (+7.4 [5.7, 9.2]). 2Wiki: 33.8, 60.5, 78.4, 81.5 (+3.1 [2.1, 4.2]).
- Some of the 1,000 questions (131) are also in the authors' HotpotQA set.
Not seen: any result of the walk in this collection.

**Predictions.** A1 +4 to +7, BETTER. A2 0 to +3, NO DIFFERENCE SHOWN most likely. A3 +1.5 to +3.5, near the bar.
