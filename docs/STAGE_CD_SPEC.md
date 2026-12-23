# STAGE C + D SPEC (pre-registered 2026-12-23; code is written only after you say go)
Common: qwen2.5:7b via rsets.llm.make_llm(mode='fresh'); MuSiQue-Ans dev 3-hop, same seeded shuffle as v1 (seed 0); agent v1 (AGENT_VERSION 1, BM25 over the question's 20 paragraphs, top-2 per search, <= 4 searches); persistent paragraph edit with shape-matched swap (v0 limitation: shape, not NER). Usable = closed-book wrong AND clean agent correct, both in fresh mode. Every table prints the structural floor and notes the 0.5% residual replay difference (1/200).

## Stage C: published-diagnoser reproduction at k=1 (AgenticRAG-FP setting; ~3.4 h compute estimate)
Data: first 150 tried questions -> ~40 usable; single fault at hop h in {1,2,3}; failed cases only (injected hop = target).
Diagnosers (re-implemented in our setting; AgenticRAG-FP, Who&When, Doctor-RAG families):
 coverage: earliest hop whose gold paragraph was read (the 'earliest-hop rule').
 judge-AAO: one call, question + gold answer + full trace -> hop number.
 judge-SbS: per hop yes/no in order, first yes.
 judge-Bin: two-step bisection over hops {1,2,3}.
 probe-frozen / probe-regen: restore hop h in the recorded evidence (final step only) / re-run the agent; earliest-first, first repair that yields a correct answer. EXPECTED near-exact (no downstream dependence in v1); reported as a sanity check, not as a reproduction.
Reported with the published reference points: coverage 0.91 / 0.00 / 0.00 at hops 1/2/3 (2608.20627), judge <= 0.48 at hops 2-3; Who&When ordering (agent-level AAO > Bin > SbS).
Pass criteria (qualitative; a miss is reported, never tuned): C1 coverage hop-1 >= 0.80 and hops 2 and 3 <= 0.20; C2 >= 20 failed cases at hop 3 (else extend n, no reinterpretation); C3 judge variants all below 0.60 at hops 2-3.

## Stage D: redundant persistent corruption pilot (~3 h)
Fault: the hop-3 supporting fact (the answer-bearing hop). k in {1,2,3} paragraphs assert the same fact: the original plus k-1 'mirror' paragraphs made by LLM paraphrase (bundles.PARA_SYS prompts) of the gold paragraph, kept only if the hop answer appears verbatim and NLI two-way >= 0.80. Corrupted = the answer replaced by the same swap in every copy. State = set of copies restored (2^k, exhaustive, certified outcomes). Truth = inclusion-minimal restored sets that give a correct answer; regimes as before.
Questions: the Stage C usable set (>= 30 with valid copies needed).
Gate (all four, else the redundancy line stops and we report the negative result):
 D1 >= 30 questions with valid copies at k=3; D2 >= 20 failed bundles with k >= 2; D3 non-trivial share >= 0.30 = failed k>=2 bundles whose minimal family is NOT 'restore exactly the corrupted copies the agent read in the all-corrupt run'; D4 best structural baseline (all copies, read-set rule, first copy, last copy) <= 0.60 exact family.
Only if D passes: Stage E (probe-policy frontier: earliest, reverse, exhaustive, adaptive; budget in probes), specified separately.
