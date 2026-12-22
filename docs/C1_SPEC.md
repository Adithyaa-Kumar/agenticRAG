# C1 SPEC v0: multi-fault attribution in agentic multi-hop RAG (pre-registered gate; commit before running scripts/c1_gate.py)
Date 2026-12-22. Decision trail: D18 (novelty reset), D20 (gap analysis), D21-D22 (MultiHop-RAG has no hop chains -> MuSiQue, approved by user).

## 1. Question
AgenticRAG-FP injects ONE certified fault per trajectory and finds that coverage-based diagnosis behaves as an earliest-hop rule (0.91 at hop 1, 0.00 at hops 2-3). The set-valued minimal-repair-family paper (MRFR) is synthetic/arithmetic and bounded to pairs. C1 asks: when 1, 2 or 3 hops are corrupted in a real LLM agentic RAG run, (a) which faults are necessary to repair (the minimal repair family over the injected hops), and (b) how do single-fault diagnosers (earliest-hop, LLM judge on the trace, frozen-hop repair, leave-one-out) fail as the number of faults grows?

## 2. Setup (v0, all frozen in code/config)
Data: MuSiQue-Ans dev (CC BY 4.0; licence to re-verify on the repo), 3-hop answerable questions whose hop answers occur verbatim in their supporting paragraph; each question's own 20 paragraphs are the retrieval pool (BM25, top-2 per search). Agent: Qwen2.5-7B, greedy, prompts in src/rsets/agent_rag.py (AGENT_VERSION 1), up to 4 searches then a forced answer. Fault = replace every occurrence of the hop's answer in its supporting paragraph by a surface-shape-matched entity taken from other questions' hop answers (v0 limitation: shape, not NER type). Repair = restore the clean paragraph (oracle correction). Fault configurations = the 7 non-empty subsets of hops {1,2,3}; ground truth = exhaustive restore states (<= 8 distinct runs per question) and the inclusion-minimal repair sets (same analyze() as Phase 0). A question is usable if: closed-book wrong, clean agent run correct, all three faults constructible.

## 3. Gate (declared before the run)
GO if every one of the 7 cells has >= 20 failed trajectories (all injected faults restored fixes it; none restored fails) among >= 150 tried questions. EXTEND if some cell is short but needs <= 3x the usable count. Otherwise NO-GO and C1 falls back to C3 (repair experiment on the MultiHop-RAG bundles).

## 4. What the data may show (and what it would not support)
- Chain structure predicts mostly unique_joint repair sets (every harmful fault must be repaired) and few 'multiple' families; the contribution then is the necessary-set vs injected-set gap (masked/healed faults; harmful subset smaller than injected) and the failure of single-fault diagnosers at k >= 2, not alternative-set ambiguity.
- It does not support claims about other models, retrievers, or datasets; swaps are shape-matched; the pool is small (20 paragraphs); clean accuracy is conditional on the clean-correct filter.
- Planned after GO (separate spec): diagnosers earliest-hop, trace-reading LLM judge, frozen-hop repair, LOO, Shapley; set-valued metrics from PHASE1_SPEC; paired bootstrap by question.
