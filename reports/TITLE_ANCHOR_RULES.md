# PairRepair and the closest published method, Title Anchors (rules fixed 2026-12-30, before any score of their method was computed here)

**Method compared.** Dense-seeded entity walk with title anchors, arXiv 2612.36692, primary version, rebuilt from the paper's description (its code licence could not be confirmed, so no code was copied): spaCy en_core_web_sm names without dates and numbers, title anchor weight 30, top 3 dense passages as seeds (0.9 of the restart mass, softmax with temperature 0.05), 0.1 on question names, damping 0.7, 30 iterations.

**Differences from the paper, all known in advance.** Encoder nomic-embed-text (ours in every arm) instead of BGE-base. Top 10 passages for every arm instead of 5. Our reader prompt. The paper does not say how question names are found; we use the same spaCy pipeline.
**In their favour:** they tuned their settings on these same HippoRAG question sets. PairRepair was tuned on neither.

**Guard against a weak copy.** The rebuilt walk must raise Recall@5 over dense search by at least half of the paper's gain on both sets: +10.0 points on 2Wiki (paper +20.02) and +3.0 on MuSiQue (paper +6.07). If not, the comparison is NOT VALID and may not be reported as a comparison.

**Data.** The HippoRAG sets, 1,000 questions each, qwen2.5:7b, the paper's agent prompt, answer first. Arms: hybrid search; hybrid + PairRepair; walk; walk + PairRepair.

**Verdicts, per dataset.**
- T1. Does PairRepair improve the closest method too? walk + PairRepair minus walk: PASS at +2.0 EM or more with a 95% interval above 0. Decided on 2Wiki; MuSiQue is reported with the same bar and is expected to fail, as PairRepair did there before.
- T2. Head to head: hybrid + PairRepair minus walk. BETTER, WORSE or NO DIFFERENCE SHOWN, by the 95% interval. No bar. All outcomes are reported, WORSE included.

**Limits.** A rebuilt method, small corpora, one model. We already compared with a simplified joint selection inside the top 30 (KNIT-like) in the wider test: PairRepair +6.6 against +1.1 EM on 2Wiki.

**Correction, 2026-12-31, before the report of any answer run was seen.** The first copy of the walk was faulty: it gave a passage the title anchor only where spaCy had found the name inside that same passage. In the paper (Eq. 2) the anchor exists for every passage whose title is the name. 429 links were missing on 2Wiki and 542 on MuSiQue. The guard did not catch it, because it asks for half of the published gain only. The copy is corrected in scripts/title_anchor_compare.py with a test; names that match a title: 2,835 on 2Wiki (paper 2,878, slightly larger corpus) and 4,102 on MuSiQue (paper 4,100). Verdicts, bars and data stay as they were. The evidence check of 2026-12-31 and any answer report made with the faulty copy are withdrawn.

**Second correction, 2026-12-31, before any answer with the corrected copy.** Questions whose prompt was too long for one search were left out: 153 of 1,000 on 2Wiki with the faulty copy, about 90 expected with the corrected one. They are easier questions, on which the walk does better (81.8 against 78.1% complete evidence in the workspace), so leaving them out works slightly against Title Anchors. Now no question is left out: the last passages are dropped until the prompt fits, by the same rule in every arm. In the workspace this changes complete evidence of the walk from 78.4 to 78.2%. PairRepair always exchanges here. The guard now also asks that the number of names that are a title lies within 5% of the paper's Table 1; the faulty copy had 2,442 against 2,878 and would have failed. Verdicts and bars unchanged. Seen before this correction: the withdrawn answers with the faulty copy (T1 +1.3 [0.2, 2.5], T2 +1.5 [-1.2, 4.3]).
