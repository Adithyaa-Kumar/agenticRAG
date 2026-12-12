# RESOURCES: set-valued failure attribution in parallel multi-agent RAG

Status legend: **READ** = full text read; **SEEN** = title/abstract/snippet only (read before citing);
**MEM** = ID from memory, unverified (confirm before citing).

## 1. Hardware budget (RTX 3050 6GB Laptop GPU, per your nvidia-smi)

| Role | Ollama tag (primary backend) | Local GGUF backup | Plan |
|---|---|---|---|
| primary | `qwen2.5:7b` (~4.7 GB) | models/gguf/qwen2.5-7b-instruct-q4_k_m.gguf | full offload expected; lower `num_ctx` if the smoke test shows CPU spill |
| replication, judge | `llama3.1:8b` (~4.9 GB) | models/gguf/llama-3.1-8b-instruct-q4_k_m.gguf | partial offload expected on 6 GB |
| dev | `qwen2.5:3b`, `llama3.2:3b` (~2 GB each) | qwen2.5-3b / llama-3.2-3b GGUF | build and debug here first |

Backend: Ollama (installer bundles CUDA). llama-cpp-python is not used because upstream Windows CUDA wheels are paused.
Ollama stores its own copy of each model outside this folder.

Real VRAM residency and tokens/s come from `scripts/smoke_test.py`; plan sample sizes from those numbers.
Disk: about 15 GB of downloads, keep 40 GB free. Training is **not** needed for the core study (inference only);
the one optional training task is a small DeBERTa dependence-cluster classifier (RQ4 stretch).

## 2. Datasets

| Key | Source | Role | Notes |
|---|---|---|---|
| multihoprag | HF `yixuantt/MultiHopRAG`, repo github.com/yixuantt/MultiHop-RAG | PRIMARY | 2556 queries, evidence in 2-4 news docs, ODC-BY. Natural syndication gives real source dependence. Schema checked by `verify`. |
| musique_val | HF `dgslibisey/MuSiQue` | replication | used by AgenticRAG-FP, so results are comparable. Redundancy must be injected synthetically. |
| hotpot_val | HF `hotpotqa/hotpot_qa` (distractor) | replication (optional) | script-based dataset; downloader falls back to the parquet branch. |
| agenticrag_fp | HF `anote-ai/AgenticRag` | reference | closest prior benchmark; for comparison and sanity checks. |

## 3. Reference code (read only)

- `refs/MultiHop-RAG`: dataset authors' retrieval/QA scripts (BM25, hybrid, RRF, rerank, agentic graph). Check `qa_evaluate.py` for the official QA metric and how null queries are handled.
- `refs/Research-AgenticRAG`: AgenticRAG-FP. **No LICENSE file**, so default copyright applies. Read `src/agenticrag/corruption.py` (certified span corruption with `answer_fact`, `bridge_entity`, `salient_entity` strategies, CRC32-seeded) and `diagnosers.py`, then **reimplement independently** and cite. Do not paste code. Optionally email the authors for permission.
- `refs/EDGE`: has a LICENSE file (check its terms before reusing anything). Read for how multi-error baselines are scored.

## 4. Reading list (priority order)

**Tier 1: must read fully before Phase 1**
1. Pothuru, *When Failures Propagate: Causal Failure Attribution in Agentic RAG*, ACL REALM 2026, arXiv:2608.20627. **READ.** Single injected fault, sequential hops, oracle-assisted diagnosers; limitation section invites entanglement-aware diagnosis.
2. EDGE, *Error Dependency Graph-Guided Multi-Error Attribution*, arXiv:2609.01360. **READ.** Category-level dependency graph, sequential traces.
3. Doctor-RAG, arXiv:2604.00865. **SEEN.** Earliest-failure localization with prefix reuse.
4. EMFA, *Error-Propagation Modeling for Failure Attribution*, arXiv:2610.11600. **SEEN.** Single decisive agent-step target.
5. Zhang et al., *Which Agent Causes Task Failures and When?* (Who&When), arXiv:2505.00212. **SEEN.**

**Tier 2: novelty-defence set (skim, then build the comparison table)**
FALAT 2606.00765, BLADE 2610.18780, DCFA 2609.04749, *Who Broke the System?* 2607.07989, *From Local Errors to System Failures* 2611.31063, StepFinder 2606.03467, *Can Failed Trajectories Reveal Where Agents Go Wrong?* 2610.13105, *Mechanistic Study of Automated Failure Attribution* 2610.28811, *Constructing Causal Error Graphs* 2609.32514, *Why RAG Fails: A Graph Perspective* 2605.14192. All **SEEN**.
Cited in EDGE's reference list (IDs taken from there, still read before citing): TRAIL 2505.08638, AgentDebug 2509.25370, AgentRx 2602.02475, CHIEF 2602.23701, CDC-MAS 2509.08682.

**Tier 3: datasets and base methods**
MultiHop-RAG, arXiv:2401.15391 (confirmed by the repo README). MuSiQue arXiv:2108.00573, CRAG arXiv:2406.04744, FRAMES arXiv:2409.12941 (IDs from AgenticRAG-FP's citations; **MEM** until opened).

**Tier 4: theory for the formal section (all MEM, verify)**
- Halpern & Pearl, *Causes and Explanations: A Structural-Model Approach* (2005): actual causation and overdetermination, the formal basis for null and non-unique regimes.
- Halpern, *Actual Causality* (MIT Press, 2016).
- Zeller & Hildebrandt, *Simplifying and Isolating Failure-Inducing Input* (IEEE TSE, 2002): delta debugging (ddmin), the template for cluster-level minimal-set search.
- Adaptive group testing (Dorfman 1943; Du & Hwang): probe-complexity bounds.
- Ghorbani & Zou, *Data Shapley* (ICML 2019): sampled-Shapley baseline.

## 5. Tooling and identifiers

- Inference: Ollama (`rsets.llm.OllamaLLM`), greedy decoding (temperature 0, top_k 1, fixed seed), disk-cached (`CachedLLM`).
- Stats: scipy, statsmodels (McNemar, bootstrap CIs clustered by question).
- Identifiers: ORCID now; Zenodo DOI per release; arXiv needs an endorser for first-time authors, so ask a faculty member early.
- Venue: workshop-tier first (Pothuru appeared at ACL REALM 2026). Check the current call for papers; deadlines change each cycle.

## 6. Decisions locked in

- Topology: 3 specialists + 1 arbiter, parallel evidence ownership, deterministic greedy decoding.
- Ground truth: exhaustive enumeration over fault clusters (at most 8 arbiter runs per bundle with at most 3 faults), arbiter-only reruns through a specialist cache.
- Own implementation only; no code copied from unlicensed repos.

## 7. Open questions (answer from the smoke test and Tier 1 reading)

1. Real tokens/s and VRAM for Qwen2.5-7B Q4_K_M on this laptop at the chosen `n_ctx`.
2. Does MultiHop-RAG's natural syndication give enough redundancy, or must we inject paraphrased duplicates?
3. How does Pothuru score "absorbed / resisted / derailed" so our metrics stay comparable?
