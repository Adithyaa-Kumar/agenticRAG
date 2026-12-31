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
