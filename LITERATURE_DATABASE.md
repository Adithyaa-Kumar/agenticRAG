# LITERATURE_DATABASE  (novelty revalidation, 2026-12-22)
Access: FULL = full PDF read by text extraction + keyword/section reading (not every page); SNIPPET = web search result or abstract page only (unverified); NOT READ = known from memory only.
No paper below was found to contain: "set-valued", "all minimal sets", "inclusion-minimal" (keyword search over the 10 PDFs: 0 hits).

## Core ten (PDFs read)
| # | Paper (arXiv / venue) | Authors, year | Access | Actual method | Overlap with us | Precise distinction | Unresolved limitation |
|---|---|---|---|---|---|---|---|
| 1 | When Failures Propagate: Causal Failure Attribution in Agentic RAG (2608.20627) | Pothuru, Setty, Vidra, 2026 | FULL | Single retrieval agent, hop by hop. Benchmark injects a certified fault (structural or content-span corruption) at one hop; diagnosers predict stage+hop; counterfactual probes (incl. propagation-aware repair) with a 4-probe budget; Claude Haiku 4.5 / GPT-4o-mini | Evidence-level corruption of one certified fact span; counterfactual repair as diagnostic; attribution scored against known injection site | One injected cause, hop-level target; no parallel specialists/arbiter; no redundant copies; no set-valued target. No licence on code (reimplement, cite) | Small cells (n=7 in some); single cause |
| 2 | EDGE: Error Dependency Graph-Guided Multi-Error Attribution (2609.01360) | Hou, Pitre, Fang, Wang, 2026 | FULL | Dependency graph between ERROR CATEGORIES learned from TRAIL/MAST annotations (Suppes screening, CAPRI pruning, LLM counterfactual repair to validate edges); two-stage LLM judge | Multiple errors, dependency, counterfactual validation | Dependence is causal cascade between error types in agent traces, not redundancy of evidence; category-level output; no injection; no minimal sets | Labels from existing annotations (MAST labels LLM-made, not human-validated) |
| 3 | ContextCite (2409.00729) | Cohen-Wang, Shah, Georgiev, Madry, 2024 | FULL | Random context ablations -> sparse linear surrogate of response log-prob; scores per source; LDS and top-k drop metrics | Counterfactual ablation of context sources | Additive per-source scores. App. C.4 itself hypothesises that linearity "may cease to hold when many sources contain the same information... only affected by excluding every one of these sources". Stated, not tested; not about faults or minimal sets | No treatment of redundancy; single-model generation, not pipeline correctness |
| 4 | AttriBoT (2411.15102, ICLR 2025) | Liu, Kandpal, Raffel, 2025 | FULL | Efficient approximation of LOO attribution: KV caching, hierarchical pruning, proxy models; Leave-k-Out for contiguous spans approximates the sum of LOOs | Group-level counterfactual (Leave-k-Out) AND efficiency motivation | Groups are positional/hierarchical to save compute, not dependence-aware; target is still per-span LOO; no correctness-based repair sets | Inherits LOO's blindness to redundancy |
| 5 | Which Agent Causes Task Failures and When? (Who&When, 2505.00212) | Zhang et al., 2025 | FULL | Benchmark; decisive error = single (agent, step) whose correction fixes the task | Counterfactual definition of the culprit | Single decisive error by definition | Accuracy low (8.77% step-level in paper) |
| 6 | Why Do Multi-Agent LLM Systems Fail? (MAST, 2503.13657) | Cemri et al., 2025 | FULL | 14-mode failure taxonomy, annotated traces, LLM annotator | Failure taxonomy | Taxonomy of failure modes, no counterfactual ground truth, no evidence redundancy | Our RETRIEVAL/SPECIALIST/ARBITER/NONE labels are not an independent contribution |
| 7 | MultiHop-RAG (2401.15391) | Tang, Yang, 2024 | FULL | Multi-hop RAG benchmark; inference/comparison/temporal/null queries with evidence_list facts | Our data source | Dataset only | Licence to re-verify from the repo/dataset card (ODC-BY recorded earlier) |
| 8 | What is your data worth? Data Shapley (1904.02868) | Ghorbani, Zou, 2019 | FULL | Shapley value + TMC/G-Shapley approximations for data valuation | Group-aware marginal contribution baseline | Averages marginal contributions; yields a score vector, not minimal repair sets; duplicate points share credit | Sampling cost; baseline only |
| 9 | Simplifying and Isolating Failure-Inducing Input (IEEE TSE 28(2), 2002) | Zeller, Hildebrandt | FULL | ddmin: returns ONE 1-minimal failing test case; minimality defined locally (n-minimal) | Search skeleton for Contribution 3 | Returns a single 1-minimal result by design; no dependence grouping; no enumeration of ALL minimal sets. DOI not yet verified | Local minimality only |
| 10 | Doctor-RAG (2604.00865) | Jiao et al., 2026 | FULL (partial reading) | Diagnose earliest erroneous step in agentic RAG, then tool-conditioned local repair reusing valid prefixes | RAG fault diagnosis + minimal-cost repair | "If multiple errors occur along the same trajectory, the earliest is chosen" = single-error target; sequential agent | -- |

## Additional papers found in two search rounds (SNIPPET unless stated; must be read before being cited as fact)
| Paper | Why it matters | Status |
|---|---|---|
| RISE, "Context Dependence and Reliability in Autoregressive LMs" (2602.01378; Sengupta, Pandey, Maharjan, Eliassen 2026) | Redundancy-insensitive per-unit attribution (conditional mutual information); duplicate-invariance; group attribution only as an appendix lemma; no set-valued/minimal-set search, no multi-agent faults; GPT-2/SQuAD. Fetched abstract page: details above | Closest "dependence-aware attribution" competitor to Q1; per-unit scores only |
| MP-Bench, "Rethinking Failure Attribution in MAS" (2603.25001; In, Tanjim et al., 2026, ICML 2026) | Argues MAS failures admit multiple plausible attributions; multi-perspective benchmark | Closest to "attribution is not single-valued". Ambiguity comes from annotators/trajectories, not controlled evidence redundancy with exhaustive counterfactual ground truth. Full text NOT read |
| Cited but Unused: Parametric Provenance in RAG (2611.17161) | Reports LOO provenance near chance where evidence is redundant | Empirical support for our motivation; SNIPPET |
| How Context Attribution Handles What the Model Already Knows (2607.23804) | Task-correctness-based necessary/sufficient context subsets | Overlaps with "sufficient subset" notion; SNIPPET |
| Shapley-based attribution for RAG (2507.04480) | Shapley vs cheaper approximations for retrieved documents | Baseline competitor; SNIPPET |
| CausalFlow (2605.25338), DCFA, CAR (cited in 2609.25960) | Interventional step-level attribution/repair for agent failures, dependency graph + counterfactual refinement | Single-step interventions; SNIPPET |
| Halpern & Pearl actual causality (HP 2005; Halpern 2016); NESS test; Chockler & Halpern 2004 | Formal theory of minimal causes, overdetermination, contingencies: our "repair set" is close to an HP/NESS minimal sufficient cause. NOT READ; must be cited and positioned | CRITICAL to position: the concept is not new in philosophy/AI, only its use here |

## Answers to the ten audit questions
1. **Dependence-aware evidence attribution already proposed?** Partly. RISE (per-unit scores, GPT-2, duplicates) and ContextCite's own limitation note. Not for pipeline correctness, faults or repair sets.
2. **Cluster-level counterfactual interventions in RAG attribution?** Yes in weak forms: AttriBoT Leave-k-Out (positional), RISE appendix lemma. Not dependence-defined clusters aimed at repair.
3. **Equivalent Minimal Cluster Flip Set?** Not found in the 10 PDFs or two search rounds. Conceptually adjacent: HP/NESS minimal causes, ddmin 1-minimal sets, minimal hitting sets. A reviewer will raise these.
4. **Redundancy-induced LOO ambiguity addressed?** Anticipated (ContextCite C.4), observed (2611.17161), partly handled by RISE scoring. Not formalised as a set-valued ground truth.
5. **Benchmarks already evaluating the same conditions?** None found with controlled copies + exhaustive counterfactual ground truth. MP-Bench covers multiple attributions in MAS traces (different mechanism).
6. **Taxonomy distinct?** No. MAST/Doctor-RAG/TRAIL cover this; our benchmark only injects evidence faults. Do not claim it as a contribution.
7. **Repair mechanism a genuine technical contribution?** Weakest part today: ddmin + grouping is a known skeleton. It becomes a contribution only if (a) clusters are induced WITHOUT knowing the injected copies, (b) all minimal sets are recovered, (c) measured pipeline calls drop vs brute force. With oracle clusters it is trivially easy.
8. **Benchmark independently valuable?** Plausibly yes (controlled content redundancy, exhaustive labels, released cache), limited by one dataset, one 7B model, one pipeline topology.
9. **Strongest competing explanation?** "The failure of LOO under duplicates is by construction and already predicted (ContextCite C.4; 2611.17161). The set-valued formulation restates overdetermination from actual-causation theory. The cluster search is ddmin with oracle groups."
10. **Defensible contribution?** (a) A set-valued, inclusion-minimal ground-truth protocol for pipeline-level evidence attribution under controlled content redundancy, with exhaustive labels and a stability measurement; (b) the empirical size of LOO and other single-culprit baselines' failure as dependence grows, on real multi-hop data and an end-to-end multi-agent RAG; (c) conditional on Phase 2-3 results, a call-efficient cluster search with induced clusters. Not defensible: "first to notice redundancy breaks LOO", "new fault taxonomy", "novel use of delta debugging".

## NOVELTY DECISION: PARTIALLY SUPPORTED
Broad problem (attribution is non-unique under redundancy) is anticipated in the literature. The narrower formulation, benchmark and measurement are defensible; the method is defensible only if it passes the induced-cluster test. Pivot not needed; contributions 1-2 become the core, 3 is conditional.
Still unverified: MP-Bench and RISE full text; HP-causality papers; DOI of Zeller & Hildebrandt; whether prior ddmin extensions enumerate all minimal sets (search once for "enumerating all minimal failure-inducing subsets / minimal hitting set / MUS enumeration" before writing Related Work).

## Novelty revalidation 2026-12-22 (user: "various papers solve this more deeply")  - snippet/abstract level unless noted
- **MRFR / GCJR, arXiv 2608.29228 (Aug 2026), "Localizing Emergent Failures in Agentic AI: Recovering Minimal Repair Families via Counterfactual Replay"** (fetched summary): defines the set-level target 'all inclusion-minimal event sets whose counterfactual replay restores success within a size bound', separates joint necessity from alternative sufficiency, graph-constrained search with 25.3 vs 56.3 replay calls (55% saving), real-LLM pilot (Qwen2.5-1.5B, 24 cases), LLM judge baseline FEM 0. Limits stated: q<=2, oracle-assisted, no RAG, no non-monotone study, no systematic replay-noise study (averages r repeats, theta=2/3).
- AUDITA 2608.22160 (minimal cause-witness sets certified by counterfactual replay, redundancy structures); CausalLoss-Fin 2609.25960 (minimal sufficient sets, overdetermination, cites MP-Bench); Minimal Witness RL 2610.07226 (antichain of all minimal witnesses; cites prime implicants, MUS enumeration, Reiter diagnosis); MP-Bench 2603.25001; DoVer 2512.06749 (multiple distinct interventions can each repair).
- Evidence interaction in RAG: CUE-R 2604.05467 (non-additive removal; DUPLICATE operator), RepoShapley 2601.03378 (interaction-dependent chunk utility, conflicting evidence harms), 2607.20827 (coalition diagnostic under partial evidence).
- VERDICTS: Contribution 1 (set-valued minimal repair family) NOT SUPPORTED as novel. Contribution 3 (search for the family with fewer calls) NOT SUPPORTED as novel (GCJR; ddmin/MARCO are classical). Contribution 2 (controlled content-redundancy benchmark in RAG with exhaustive LLM-pipeline ground truth) PARTIALLY SUPPORTED (no RAG setting in MRFR, but incremental).
- OPEN GAPS (not found in these papers, needs a second search round before claiming): (a) repair that is NON-monotone in the restored set (partial repair harms) as a studied phenomenon; (b) effect of replay-label noise on exact family recovery and noise-aware/sequential certification of minimal sets. Our data: 59% of D3 bundles non-monotone, 88% of violations reproducible on rerun, only 58% of reruns reproduce the identical family.

## Added 2026-12-24 (search rounds for the Stage E decision; SNIPPET unless stated)
| Paper | Why it matters | Status |
|---|---|---|
| RAGForensics 2504.21668 (WWW 2025), TracLLM 2506.04202 (USENIX Security 2025), RAGOrigin 2509.13772 (IEEE S&P 2026) | trace sets of poisoned texts in one-shot RAG; PoisonedRAG-style multi-poison | SNIPPET |
| 2609.09243 In RAG We Trust? post-retrieval tampering | dose-response on corrupted passage count, one-shot RAG | SNIPPET |
| 2610.06192 Copies or Sources? | multi-agent aggregators and restated evidence | SNIPPET |
| 2510.22689 rule framework over RAG source presence | explanation rules from source-subset probing | SNIPPET |
| 2612.01085; 2609.04748; 2605.19537 | greedy nondeterminism, prompt cache, agent episodes, backend variance | SNIPPET |
| MRFR 2608.29228 | definitions, GCJR procedure, metrics (FEM, AJ, MV), limits | EXTRACT |
| 2610.26401 One Fact, Many Places | set-level masking of duplicated facts, long visual documents | EXTRACT |
| Insights from Negative Results in NLP workshop series; REALM workshop | venues for negative / agentic results; 2027 calls not seen | SNIPPET |

## Added 2026-12-26
| Paper | Why it matters | Status |
|---|---|---|
| REALHOP: Rethinking Multi-Hop Reasoning Evaluation via Behavioral Auditing (2609.36984) | Paragraph-removal necessity (BNR) with a matched control; panel-mean 16.6-27.4% on MuSiQue / HotpotQA / 2Wiki. Pre-empts Stage H's removal test as a method | SNIPPET, must read in full |
| Dissecting Agentic RAG: A Component Ablation for Multi-Hop QA with a Local 7B Model (2606.21553), Shaikh 2026 | Reproduction target. HotpotQA, Qwen2.5-7B, Ollama; baseline EM 43.1, full 53.2, hybrid-only 55.0 | Code and traces inspected, paper via page summary; read the PDF in full |

## Phase 2 (2026-12-26): how much of an agentic RAG gain is evidence, how much is the answer prompt
"Read" says what was actually checked: CODE = repository and released outputs inspected here; PAGE = full page through a summariser; ABSTRACT = abstract only. No paper below was read line by line by a person yet.
| # | Paper | Method and data | Metric | Relevant result | Answer prompt same across systems? | Outputs released | Limitation | Read |
|---|---|---|---|---|---|---|---|---|
| 1 | Dissecting Agentic RAG, Shaikh, arXiv 2606.21553 (2026) | Plan-and-execute agent, 8 ablations; HotpotQA 5,000; Qwen2.5-7B, Ollama | EM, F1 | plain 43.1, agent 53.2, hybrid 55.0 | **No** (plain text vs JSON "1-10 words") | Yes, all answers and prompts (MIT) | One model, one dataset; paper says dev set, code samples train | CODE, PAGE |
| 2 | Adaptive-RAG, Jeong et al., NAACL 2024, arXiv 2403.14403, doi 10.18653/v1/2024.naacl-long.389 | Routes between no, single and multi-step retrieval; 6 datasets, 3 models | EM, F1, Acc | multi-step beats single-step by 3-10 EM on multi-hop data | Yes, same final reader prompt file | Yes (Apache-2.0) | Older models | CODE, ABSTRACT |
| 3 | Reproducibility Study of MetaRAG, Iturra-Bocaz and Galuscakova, SIGIR 2026, arXiv 2604.19899 | Re-implements MetaRAG and 8 baselines; HotpotQA, 2Wiki, 500 each | EM, F1 | MetaRAG minus standard RAG on HotpotQA: 13.2 originally, 3.4 reproduced | **No** (standard RAG: max 3 words; others: max 5 or JSON) | Yes | Two released answer files are duplicates of other methods; released HotpotQA standard-RAG answers score 26.2, paper reports 30.8 | CODE, PAGE |
| 4 | When More Documents Hurt RAG, arXiv 2606.11350 (2026) | Scoped vs monolithic retrieval | LLM judge | Shared prompt cut its MultiHop correctness gap from 0.094 to 0.010 | Tested both | Judged logs | No 2x2 of prompt and evidence; no claim about other papers | PAGE |
| 5 | A-RAG, arXiv 2602.03442 (2026) | Agent with 3 retrieval tools; GPT-4o-mini, GPT-5-mini | LLM accuracy, contains | HotpotQA, GPT-4o-mini: A-RAG (Naive) is +2.1 by LLM judge but -2.2 by contains | **No** | None found | Authors do not discuss the disagreement | PAGE |
| 6 | Is Agentic RAG worth it?, Ferrazzi et al., arXiv 2601.07711 (2026) | Enhanced vs agentic RAG, 4 datasets | F1, NDCG, judge | Mixed; agentic costs about 3.3x input tokens | No | No | Not multi-hop QA | PAGE |
| 7 | Evaluating Open-Domain QA in the Era of LLMs, Kamalloo et al., arXiv 2305.06984 (2023) | 12 models re-judged by humans | EM vs human | InstructGPT 12.6% by EM, 71.4% by humans | n/a | Yes | One-shot QA, no agents | PAGE |
| 8 | Evaluating Open-QA Evaluation (EVOUNA), Wang et al., NeurIPS 2023 D&B, arXiv 2305.12421 | Human labels for 5 systems on NQ and TriviaQA | EM vs human | Exact match underestimates systems | n/a | Yes, used here to validate "contains" | Not multi-hop | CODE, search excerpt |
Not peer reviewed, used as a control: V. Saravanan, MSc dissertation repository, University of Liverpool (github VishalSaravanan02/Agentic-RAG): byte-identical answer prompt, +5.4 EM for the agent, and it already traces a decomposition loss to never searching the original question. That idea is therefore NOT new.

**Closest prior work is #4.** It shows the prompt confound inside its own system. Open: measuring it across published papers, a check that needs only released outputs, and the full evidence x prompt swap. Verdict: PARTIALLY SUPPORTED.
| Verbosity != Veracity (2411.07858), Zhang, Das, Zhang | Long answers signal uncertainty; cascade (CaSel) escalates from a weak to a strong model when the answer is verbose. Closest prior work to plain-first escalation. Not RAG routing | PAGE |
| TASR (2606.13814), AB-RAG (2606.29090), Decide Then Retrieve (2601.03908) | Training-free adaptive stopping or retrieval. Rule out agreement-based stopping as a new idea | Search excerpts |

## Phase 4 additions (2026-12-27; read as summaries of the page unless marked "search result only")
| Work | What it does | Difference from PairRepair |
|---|---|---|
| NeuroGraphDB (github.com/maninbook/NeuroGraphDB) | Title-mention graph, no LLM, activation spreading; full evidence@10 on HotpotQA 0.857 -> 0.940; little answer gain | A retriever, no pair scoring, not a repair of other systems |
| PAGE-RAG 2608.29753 | Graph evidence promotion, can follow existing RAG systems | Cannot add facts outside the upstream pool |
| SHREK 2611.35414 | Cross-encoder scores passage chains together | Needs an LLM-built graph and an LLM call per question |
| GBR 2612.06892 | One LLM call finds the bridge, then entity lookup | Fixed pool |
| BridgeRAG 2604.03384 | Bridge-conditioned judge, 3 LLM calls | Retrieval scores only, no answers reported |
| SEAL-RAG 2512.10787 | LLM gap repair with replacement at fixed size | LLM calls; own pipeline only |
| Set compatibility 2607.05712 | Trained scoring of whole evidence sets (abstract only) | No link following mentioned |
| AdaGATE 2605.05245, NeocorRAG 2604.27852, Return or Revise 2609.30087, RASER 2606.02488 | Search result only | Read before writing the paper |

## Phase 5 recheck (2026-12-27)
| Work | What it does | Difference from PairRepair |
|---|---|---|
| **KNIT 2612.30020** (closest; first part of the page read, limitations and code not seen) | Layer on five pipelines; greedy choice of linked passages by relevance + link weight + question-word coverage, then one LLM call keeps 5 | LLM-built graph, LLM call per question, inside the top 30, always 5 passages |
| Title Anchors 2612.36692 | LLM-free entity walk with exact title links; Qwen2.5-7B macro EM 34.2 -> 40.6; no help on news | Ranks single passages; a retriever, not a repair |
| Semantic Gain Graphs 2610.15285 | LLM scores passage pairs offline, then PageRank | Pair score ignores the question; many LLM calls offline |

## Phase 6 recheck (2026-12-28)
| Work | What it does | Difference from PairRepair |
|---|---|---|
| **SFR 2612.02064** (read through a page summary; code announced, not released) | Trained sentence selector and query correction, one extra search outside the first 50 documents, no LLM; full evidence at 70 documents: HotpotQA 76.43 -> 87.27, 2Wiki 46.00 -> 71.10, MuSiQue 36.20 -> 43.55 (BGE) | Trained, never abstains, 70 documents, no answers |
| SPARE-RAG (Information 17(10):1052) | LLM labels which passage covers which need, then repair and pruning | LLM calls, fixed candidate pool |

## Attempts 3 and 4 (2026-12-28)
| Work | What it does | Relevance |
|---|---|---|
| Structure Tax 2610.12056 (PDF read by the assistant, main text and most of the appendix, 2026-12-29) | Field order in JSON and XML; GSM8K, LogicBench, MMLU, Spider; 5 models. Answer first is worst in small models (Llama-3.1-8B on GSM8K: JSON 31.0 against 80.2) | Owns the order effect. No retrieval or evidence test. Our control |
| **IRCoT 2212.10509, Table 4** (page summary) | One-step and IRCoT retrieval, each with a direct and a chain-of-thought reader, 2 models, 4 datasets | **Closest design to attempt 4.** Computed by us: the retrieval gain is smaller with reasoning in 7 of 8 cells, the opposite of our stage 1. The authors only note that the ranking of systems holds with both readers |
| PAR2-RAG 2603.29085 (page summary) | Two answer models, GPT-4.1 and the reasoning model o3 | Gap to ReAct and to Coverage Anchor shrinks with o3 on all datasets; gap to IRCoT is mixed. Different models, so not a test of order |
| Evidence Interfaces 2607.17108 (page summary) | Varies evidence form, one direct prompt | No test of order |
| Are We Done with Multi-Hop RAG 2612.35738 (whole page read as summaries, 2026-12-29) | Audit with an answer-first single-line reader (27B and 14B, 64 tokens); most benchmark questions no longer measure retrieval; no check with reasoning first found | Its conclusion may depend on answer order; not tested by us |
| SupportChain 2611.28519 (page summary) | Planner, hop notes, 3.5 to 16.9 calls per question | Closest to the chain reader; uses LLM calls to build the chains |
| BridgeRAG 2604.03384, StepGap 2605.24733, D2R-RAG 2606.29377 (page summaries) | One bridge; LLM step checks; one repair per question | No chain-level diagnosis without an LLM |

## Search of 2026-12-30 (snippets and page summaries, for attempts 5 to 7)
| Paper | What it does | Meaning for us |
|---|---|---|
| Title Anchors 2612.36692 | LLM-free passage-entity walks; title anchors +4.27 Recall@5, entity-entity edges -0.16; limited transfer to news | Closest to attempt 7. Read in full before any claim |
| Label-free abstention on evidence graphs 2610.24030; SURE-RAG 2605.03534 | Abstention from evidence structure; sufficiency checks | Attempt 5 is occupied, and our test found no gain |
| SEAL-RAG 2512.10787 (page read as a summary) | "Replace, don't expand" at fixed size; an LLM finds gaps, writes queries, ranks | Owns the replace-at-fixed-size idea. PairRepair differs by using no LLM call and by scoring pairs |
| SPARE-RAG, Information 17(10):1052 (first half read as a summary) | Repair inside a fixed candidate pool, coverage judged by qwen2.5:7b | Same reader and datasets as ours; a comparison to consider |
| Diagnosing Evidence Utilization 2606.06758; Beyond Retrieval Failure 2610.21184 | Errors that remain when the evidence is there | The 31% wrong with complete evidence is a known problem, not a new finding |
| AAR 2604.20850 | Small trained model of passage associations, +10.1 Recall@5 on MuSiQue | A trained alternative where title links fail |

**Title Anchors 2612.36692, page read as a summary on 2026-12-30.** spaCy names, title anchor weight 30, personalized PageRank from dense seeds. Corpora 6,457 / 9,765 / 11,597 passages, "not open Wikipedia" is its own stated limit. EM with Qwen2.5-7B-Instruct on the top five: 2Wiki 38.3 -> 47.7, HotpotQA 49.4 -> 54.4, MuSiQue 14.8 -> 19.6 (different start, corpus and prompt from ours, so not directly comparable). News: walk below BM25. Code: Zenodo 10.5281/zenodo.25393005. Candidate for the comparison run.

**Search of 2026-12-30 on fair agent comparisons (snippets only).** "Is Agentic RAG worth it?" 2601.07711 compares agentic and enhanced RAG and reports no benefit from iterating retrieval in its agentic setting: must be read and cited. The target paper 2606.21553 says its baseline differs "in several respects" and names retrieval, decomposition and reranking; the snippet does not name the answer prompt. RAG Compositionality 2610.29722 reports a prompt effect on faithfulness scores. No paper found that swaps evidence and prompt across released agent configurations.

**Search of 2026-12-30 for the extra tests.**
- "Is Agentic RAG worth it?" 2601.07711 (page read as a summary): agentic and enhanced settings use different answer prompts and no experiment holds the prompt fixed; no release of predictions mentioned. Must be cited; supports the gap.
- Saravanan, "Agentic Multi-Hop RAG" (MSc dissertation, Liverpool, GitHub, MIT): one prompt, 5 passages against 9.7. Our second case.
- autonomous-agents.org, "Agent search pays off on hard questions" (web article, stored copy read as a summary): says equal-budget tests are needed and that it found few; names Lin et al. 2025 as one, where a large single search matched repeated search. **So the equal-budget idea is not ours; find and read Lin et al. 2025 before writing.**
- 2611.37839 (search snippet): matched protocol for document assessment, same prompt and same number of documents. Close in method, different question; read before writing.
- No paper found that swaps evidence and prompt across released agent configurations. "Found none" is not "first".
- **Prior work on equal budgets, found afterwards (search results only, read both before writing):** DOS RAG, "Stronger Baselines for RAG with Long-Context Language Models" 2506.03989 (EMNLP 2025, 2025.emnlp-main.1656), compares single-stage and multi-stage RAG at the same token budgets on long documents; "Fishing for Answers" 2509.04820 is the Lin et al. 2025 above, one large search against repeated search, 90 to 91% both. So "equal passages" is a control we apply, not our idea. Not seen in either result: a reanalysis of released agent logs, an equal-prompt swap, or a repair without model calls.

**Search of 2026-12-31 (closest methods).**
- **TitleBridge 2612.45681** (abstract, code and result files read; paper page not opened): closest of all, see D80. Its Full-hit@10: HotpotQA held-out 80.69 hybrid, 86.38 title rerank, 92.68 TitleBridge (492 questions, 66,581 titles); MuSiQue 27.13 / 28.44 / 34.24 (2,363). Overall on MuSiQue at ten not separable from a title-anchored walk; at five the walk is better on two hops. Must be compared and cited.
- PAGE-RAG 2608.29753 (page summary): scores connected paths together and works as a plug-in for eight systems, but only inside the top 20 of the retriever. So "joint scoring" and "plug-in" are not ours.
- AdaGATE 2605.05245 (page summary): course project; LLM finds gaps and writes new queries; HotpotQA distractor, 200 questions. "Evidence repair" as a term is not ours.
- GBR 2612.06892 (search result only): one LLM call, reranks inside the pool; states a ceiling for reranking a fixed pool. Read before we write about ceilings.
- SAG2 2610.22588, 2609.07050, 2610.21184, 2612.01979 (search results only, read before citing).
