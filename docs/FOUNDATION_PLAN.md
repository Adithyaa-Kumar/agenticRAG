# FOUNDATION PLAN (2026-12-23) - where we went wrong, what a valid instrument needs, what we can still own
Status: PLAN ONLY. No model run is authorised before Stage A passes. Claims marked [snippet] rest on search snippets or abstracts, not full texts.

## 1. Root causes (evidence from our own logs)
| # | Root cause | Evidence in this project |
|---|---|---|
| R1 | We started from a FORMAL OBJECT (set-valued truth) and built data to need it, not from a failure phenomenon that is open | D18/D20; MRFR 2608.29228 took the object; v1 C1 had one decisive hop so set structure was trivial |
| R2 | The measuring instrument was never certified before hypotheses were tested | whole-pipeline repeat agreement 0.81; label stability 0.85/0.90 (n=20, need >= 40 bundles); noise audit AFTER the fact: family identical in 14/24 reruns |
| R3 | Injected faults were never audited for realism, certainty of application, or structural shortcuts | v2: hop-1 fault applied in 8/18 (reader LLM paraphrased the entity); D3 = 5 paraphrased copies; shape-matched swaps, no NER; no structural-baseline audit (last-hop rule) |
| R4 | Substrate too weak to power claims | usable questions 40/150 (v1), 18/80 (v2); clean agent accuracy ~0.29; 7B q4 |
| R5 | Novelty was checked after building; the field moves monthly | MRFR appeared mid-project; 2026 has dozens of attribution papers |
| R6 | Gates were written for hypotheses, not for the instrument, so instrument defects surfaced as "failed hypotheses" | v2 NOT-OK came from the applied-rate check, not from the structure result |
| R7 | Pipeline shape: v4 parallel specialists is one-shot (no propagation); v1 agent has a question-words shortcut to the final hop; v2 notes put an LLM in the fault-injection path | c1_read: absorbed 0.85/0.74/0.12 by hop even when read |
Sound and reusable: exhaustive enumeration + analyze(), disk cache + call counting, scorer v3 (0 FP / 0 FN in audit), paired-bootstrap stats, MuSiQue loader, noise audit code, 141 tests, DECISION_LOG discipline.

## 2. What the 2026 literature now requires of an attribution instrument
1. Replay certificate. A history-attribution claim needs intervention-verified evidence, a frozen executable state, a measured replay certificate and an estimand-matched control, plus a detector-power control (2611.05650). It reports unseeded naive restorations disagreeing among themselves in 17/24 and 22/24 states.
2. Replay noise floor. Replica passes disagree on 9-23% of eligible per-pivot estimates under ordinary serving; vLLM batch-invariant kernels made three passes identical (2606.15621). Causal Agent Replay states that local single-stream models with fixed seeds replay exactly (2606.08275, author claim). Single-sample labels need a split-half or replicate ceiling (2612.35807).
3. Structural-cue audit. Independent-step classifiers pick the annotated step in 311/311 trajectories on one Who&When Pro subset; 'blame every speaker' ties GPT-4.1 on micro-F1 but trails on exact-set accuracy (1.5 vs 20.7) (2610.17747). Structural baselines matter (2610.16661).
4. Label admissibility. Fault realism, injected-vs-clean distributional comparability, detector-independent labels, human audit of injected faults (CatchBench 2608.22808).
5. Ground-truth uncertainty is acknowledged: DoVer (ICLR 2026, 2512.06749) analyses uncertain Who&When annotations; 'Seeing the Whole Elephant' finds that in at least 21% of Who&When cases output-only logs cannot support reliable attribution (2604.22708).
Our benchmark meets (1)-(4) only partially, which is why results kept dissolving.

## 3. Crowded vs open (snippet-level unless stated)
| Element | Status | Prior art |
|---|---|---|
| set-valued minimal repair family + call-saving search | TAKEN | MRFR 2608.29228 (GCJR; q <= 2; no RAG) |
| Shapley / interaction credit with replay budget | TAKEN (agents) | Causal Agent Replay 2606.08275 |
| replay-budget allocation by predictor | TAKEN (MAS traces) | zero-replay debugging 2606.14805 |
| replay noise / ceilings | TAKEN (tokens, steps, video) | 2606.15621, 2612.35807, 2608.15685 |
| redundant copies break removal-based attribution; set-level masking | TAKEN (visual docs) | One Fact, Many Places 2610.26401; RAGonite |
| hitting-set repair of claim sets | TAKEN (claim sets) | QXR 2601.13600 |
| agentic RAG interventional benchmark, single content fault, earliest-first 2/4-probe budgets | TAKEN (baseline) | AgenticRAG-FP 2608.20627 |
| **Declared unfinished by AgenticRAG-FP** | OPEN | no-op control, probe-order (earliest/reverse/exhaustive), budget-4 depth-3 re-diagnosis, suffix-divergence, persistent corpus-level corruption, path-aware probe choice by fault type, reporting uncertainty when hops stay entangled |
Open intersection (hypothesis, one search round done): agentic RAG x persistent corpus corruption with REDUNDANT copies x probe policy under a replay budget and replay noise. No snippet matched all three.

## 4. Two novelty lines, built as ONE paper
Working title: "Which copies to fix? Budgeted counterfactual diagnosis of redundant persistent corruption in agentic RAG".
- OWN idea (from our D-tier work): persistent corruption with k redundant copies of a false claim in an agentic multi-hop corpus. Truth = inclusion-minimal sets of COPIES to fix, which depend on the trajectory (which copies the agent reads). Question: do single-culprit diagnosers (earliest-hop, judge, leave-one-out) collapse as k grows, and how much of the apparent difficulty is structure vs noise.
- FUTURE-WORK idea (AgenticRAG-FP section 9): probe policy under budget (earliest/reverse/exhaustive/adaptive), no-op control, budget-4 depth-3, fault-type-aware probe choice, uncertainty report when entangled.
- Joint claim: accuracy-vs-replays frontier of probe policies on a benchmark whose labels carry a measured noise ceiling and a structural-baseline floor.
Honest risks: (a) the policy part is best-arm-identification in disguise: the contribution is the setting plus measurement, not a new algorithm; (b) with 7B local models faults may be absorbed (v1 pattern, matches AgenticRAG-FP pooled recovery 0.71/0.70/0.27); (c) 'which copies' may reduce to 'fix every copy read', which would make the set structure trivial. Stage D tests (c) before any policy work.

## 5. Foundation architecture v5 (each layer has a gate)
- L0 Inference qualification. Same model, same weights (qwen2.5-7b q4 gguf already local). Certificate = 200 prompts x 3 independent server restarts x {alone, interleaved with other requests}: byte-identical outputs. PASS -> pathwise labels allowed. FAIL -> labels are K-replicate success probabilities (K=5) with a split-half ceiling reported; no exact-family claims.
- L1 Substrate. Agentic RAG over MuSiQue 3-hop, BM25 over each question's 20 paragraphs, ReAct agent v1 (no notes channel). Reproduce AgenticRAG-FP's harness only after verifying the repo licence (HF card says MIT; repo not verified; earlier I recorded 'no LICENSE'); otherwise reimplement from the paper.
- L2 Fault model. Faults are CORPUS EDITS (document text), never LLM-written text, so application is certified by construction; 'applied' = the edited document is read. Redundancy: k in {1,2,3} paraphrased copies of the corrupted fact placed in distinct documents (NLI two-way >= 0.80, reuse bundles.py machinery). Human-audit 30 injected faults for realism.
- L3 Truth. Exhaustive restore states over copies; outcome per state from L0 mode; minimal-family computed; stability ceiling reported with every label table.
- L4 Diagnosers (reproduction set): coverage/earliest-hop, LLM judge as All-at-Once / Step-by-Step / Binary Search (Who&When), frozen-hop repair, suffix regeneration (AgenticRAG-FP), leave-one-out, Shapley (existing), structural baselines (first, last, all, all-singletons, read-set overlap). All re-implemented in our setting and disclosed as such.
- L5 Evaluation. Exact family, recall, valid, probes; paired bootstrap by question; power statement up front (MDE); structural floor and noise ceiling printed beside each number.

## 6. Stages, gates, kill rules (one stage open at a time)
| Stage | What | Cost | Gate / kill |
|---|---|---|---|
| B (now, no model) | python scripts\structural_audit.py on existing C1 tables | seconds | If last-hop or another structural rule >= 0.80 pooled on v1/v2, those substrates cannot rank diagnosers: document and do not reuse. |
| A | L0 certificate script (written after you approve section 5) | ~1 h | PASS -> exact labels; FAIL -> replicate mode, K=5 |
| C | Reproduce AgenticRAG-FP qualitative pattern with L4 diagnosers on k=1 (their setting) | ~2 h | coverage = earliest-hop rule (hop-1 hit ~0.9, later ~0); judge and frozen-hop both far above coverage at hops 2-3. Mismatch is reported, not tuned. |
| D | 40-question pilot of redundant persistent corruption, k in {1,2,3} | ~1 h | (i) fault applied by construction, (ii) >= 20 failed bundles with k >= 2, (iii) share of non-trivial families (not 'fix all copies read') >= 0.30, (iv) best structural baseline <= 0.60. Fail any -> stop this line and report. |
| E | Probe-policy frontier (earliest, reverse, exhaustive, adaptive) | ~3 h | adaptive beats earliest-first at equal probes with paired CI excluding 0 on >= 2 settings; else report negative frontier. |
| F | Write-up, Zenodo/ORCID/arXiv | - | similarity target < 12% through original writing |
Each stage: spec committed first, one script, one report, no post-hoc threshold edits; an instrument change = new version + new spec.

## 7. Novelty ledger (verdicts are provisional)
- set-valued repair families: NOT SUPPORTED (MRFR).
- budgeted/adaptive replay in agentic RAG with redundant persistent corruption: PARTIALLY SUPPORTED (declared open by AgenticRAG-FP; one snippet-level round, no direct hit). Second round and full-text reads of 2606.14805, 2606.08275 and 2610.26401 are required before Stage D.
- noise ceiling as a measurement: NOT SUPPORTED as a standalone contribution (2606.15621, 2612.35807); kept as a validity component.

## 8. Housekeeping rules from now on
No patch zips: stage scripts only. MASTER_CONTEXT.md is rewritten once after Stage B. C1 v1/v2 code and tables stay as archived evidence (frozen, not extended). Phase 0-2 code stays (reused for L2/L3).

## 9. Decisions needed from the user (defaults in brackets)
1. Accept the joint paper line in section 4 [yes]; 2. you open https://github.com/anote-ai/Research-AgenticRAG and tell me whether it has a LICENSE file and which one [reimplement if none]; 3. whether you can run llama.cpp (llama-server) or only Ollama on your machine [Ollama; certificate then tests Ollama as-is].

## AMENDMENT 1 (2026-12-23, after Stages A and A2)
Results (all pre-registered): Stage A NOT-CERTIFIED (identical in all 5 passes 0.825; r4 after restart == r1 exactly; shuffled/warm passes differ 7.5-14.5%, and the differences change parsed actions, e.g. different search queries, different closed-book answers). A2: 'nonce' NOT-CERTIFIED (0.88): cross-prompt prefix sharing is NOT the cause (hypothesis refuted). 'fresh' (model unloaded after every request) CERTIFIED-EXACT (0.995 identical across a sequential and a shuffled pass; 1 of 200 prompts still differed). Cost: 1236 s vs ~130 s per 200 prompts, i.e. ~6.2 s per call, ~9.5x slower.
Decisions: (1) fresh mode is the inference mode for every stage from here (rsets.llm.make_llm, cache file '<model>__fresh.jsonl', never mixed with legacy caches). (2) All Phase 0-2 and C1 v1/v2 labels were produced on a warm server: they are history-dependent single samples, usable as pilot evidence only and to be disclosed as such. (3) The cause is server state that persists while a model is loaded; its exact mechanism is unknown and we do not need it to proceed.
Correction to Section 6 of this plan: Stage C as written ('reproduce AgenticRAG-FP incl. frozen-hop and suffix-regeneration') is ill-posed on the v1 agent. v1 keeps raw evidence and never re-reads a paragraph, so there is no downstream dependence for those probes to mislocalize: restoring the corrupted hop is expected to repair it near-exactly. Stage C is therefore reduced to what is testable (coverage rule, three LLM-judge styles, probe sanity) and the dependence question is left to the notes-style substrate only if Stage D passes. Stage D moves to the decisive hop with redundant copies (the v1 agent, where multiple minimal sets can arise without propagation). Specs: docs/STAGE_CD_SPEC.md.
