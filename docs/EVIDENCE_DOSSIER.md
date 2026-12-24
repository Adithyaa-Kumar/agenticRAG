# EVIDENCE DOSSIER (2026-12-24): everything we measured, everything we cite, and how they relate. No paper text. Claims are limited to what a number below supports.
Evidence levels: [F] fresh (certified replay, 0.995) | [W] warm server (history-dependent single sample; pilot evidence only, must be disclosed) | [S] structural audit, no model.
Literature access: FULL = PDF read | EXTRACT = fetched and summarised by a reader model, not read page by page | SNIPPET = search result only (unverified, not citable as fact until read).

## 1. Our findings ledger
| ID | Finding | Numbers | Level | Source / caveat |
|---|---|---|---|---|
| F1 | Foundation passed | accuracy 0.9033 (n=300); scorer FP 0/1145, FN 0/487; repeat agreement answers 0.99, whole pipeline 0.81 | W | MultiHop-RAG, pipeline v4, qwen2.5:7b |
| F2 | Single-culprit methods collapse as redundancy grows (parallel multi-agent pipeline) | exact family D0-D3: LOO 1.00/0.87/0.56/0.46; Shapley b10 1.00/0.51/0.16/0.00; LLM judge 0.38/0.09/0.02/0.00; LOO exact 0/7 (D1), 0/18 (D2) when smallest repair set has size >= 2 | W | Phase 1; does NOT replicate in the agentic substrate (F12) |
| F3 | Plain levelwise search is exact and cheap enough; dependence-aware search not better | D3 exact: levelwise 1.00 (16.10 calls), loo_pairs 0.90 (12.92), ddmin_enum 0.85 (21.08), random_cluster 0.79, cluster_ddmin_enum 0.72; H5b vs levelwise FAIL, H6 vs random clusters FAIL | W | Phase 2, D16 |
| F4 | Non-monotone repair is noise-like | state flip 0.021; 0.88 of violations reproduced; family identical in 14/24 reruns; break rate 1.4% (D2) / 2.7% (D3) per added unit; best aggregation rule 0.756/0.802 vs majority 0.721/0.792 | W | no mechanism claim (D20) |
| F5 | MuSiQue agent (v1): early faults are healed, hop 3 decides | single-fault failed/absorbed hop1 6/34, hop2 8/32, hop3 35/5; usable 40/150 | W | C1 v1 |
| F6 | The corrupted paragraph is usually read | read 34/40 (hop1), 27/40 (hop2), 40/40 (hop3); absorbed hop-1 cases read 29/34 | W | c1_read, D27 |
| F7 | Structure alone solves much of C1 v1 | k>=2 pooled n=121: last_hop 0.74, first_hop 0.04, all_faults 0.12, all_singletons 0.03, LOO 0.79; v2 notes agent n=56: last_hop 0.46, LOO 0.55 | S | Stage B; v2 fault-application rate hop1 8/18 = 0.44 (gate NOT-OK) |
| F8 | Warm local serving is history-dependent | 200 real prompts, identical in all 5 passes 0.825; agreement with pass 1: 0.925 / 0.855 (shuffled) / 1.000 (after restart) / 0.870 | W | Stage A, Ollama 0.40.25; scooped as a topic (section 2) |
| F9 | Fresh mode (unload per request) is certified | nonce prefix: 0.88 identical (NOT certified); fresh: 0.995 (1/200 differed); 6.2 s/call, 9.5x slower | F | Stage A2, D31 |
| F10 | AgenticRAG-FP pattern reproduces on a local 7B | recovery hop1/2/3 0.80/0.78/0.12 (published 0.71/0.70/0.27); failed n 8/9/36; coverage 0.88/0.00/0.03; judge_aao 0.00/0.33/0.53; judge_sbs 0.25/0.44/0.06; judge_bin 0.00/0.11/0.83; frozen-hop 0.12/0.22/0.97; regeneration 1.00/1.00/1.00 | F | Stage C, 41 usable; n small at hops 1-2 |
| F11 | Redundant persistent corruption defeats the agent in proportion to corrupted copies | failed 5/16/37 of 40 for 1/2/3 corrupted copies; failed k>=2 bundles 53; non-trivial share 0.849; floors all_copies 0.06, first 0.13, last 0.09, all_singletons 0.38, read_set 0.15 | F | Stage D, 14107 s, 175 tried, hop-3 copies, LLM-made mirrors |
| F12 | Repair is alternative-sufficient; simple search is near-optimal | k=3 failed n=37 (multiple 27, unique singleton 9, joint 1): LOO 0.92 [0.81,1.00] at 3 probes; levelwise 1.00 at 3.43; GCJR-style over all copies 0.97 at 3.43; over the read-set slice 0.97 at 3.14; monotone lower bound 3.22; slice covers truth 0.97; unread copy in truth 0.00; Shapley b10 0.27 (returns one set only) | F | Stage E1; gates E1b FAIL, E1c NOT SUPPORTED, E1d FAIL |

Known weaknesses: one model, one dataset, one agent; 40 questions; mirrors are LLM-made (NLI >= 0.80); swap is shape-matched not NER; k=2 and k=3 rows share runs (the question is the cluster); every [W] number predates the certification.

## 2. Literature map
| Paper | Access | Role for us |
|---|---|---|
| AgenticRAG-FP 2608.20627 (REALM 2026) | FULL | closest prior art; single fault; persistent corpus corruption left open; our Stage C reproduces its pattern |
| MRFR / GCJR 2608.29228 | EXTRACT | set-valued minimal repair families; q<=2; no RAG; graph screening prunes nothing among parallel copies; exactness only inside its domain; hidden edges 0.552; its baseline is exhaustive over sets of size <=2 |
| Doctor-RAG 2604.00865 | FULL (partial) | coverage-style diagnosis + repair in agentic RAG; a baseline family |
| Who&When 2505.00212; MAST 2503.13657 | FULL | judge baselines (AAO / SbS / Bin) and failure taxonomy |
| EDGE 2609.01360; ContextCite 2409.00729; AttriBoT 2411.15102; Data Shapley 1904.02868; Zeller-Hildebrandt ddmin 2002 | FULL | attribution baselines and the search skeleton |
| MultiHop-RAG 2401.15391; MuSiQue (Trivedi et al., TACL 2022) | FULL / not read | datasets; MuSiQue licence still to verify from the release itself |
| RAGForensics 2504.21668; TracLLM 2506.04202; RAGOrigin 2509.13772 | SNIPPET | trace sets of poisoned texts in one-shot RAG, multiple poisons per query: removes novelty from "redundant poison -> set of culprits" outside agentic trajectories |
| 2609.09243 (post-retrieval tampering) | SNIPPET | dose-response on number of corrupted passages in one-shot RAG: fooled rate 0.4% -> 72.0% with three modified; our dose-response is the agentic version |
| 2610.06192 (copies or sources) | SNIPPET | aggregators in multi-agent systems let copies outvote sources; related to our aggregation question, different setting |
| CONFACT (IJCAI 2025, via a secondary summary); 2504.13079 MADAM-RAG | SNIPPET | RAG tends to follow the majority under conflict |
| 2510.22689 (rule framework over source presence) | SNIPPET | explains black-box RAG outputs with rules over which sources are present: closest to reading an aggregation rule off subset tables; one-shot, no corruption/repair |
| 2610.26401 One Fact, Many Places | EXTRACT | single-region masking fails when a fact has copies (long visual documents); not agentic, no repair sets |
| 2507.04480; RISE 2602.01378; 2611.17161; 2607.23804 | SNIPPET | redundancy and attribution in RAG |
| 2612.01085; 2609.04748; 2605.19537; 2408.04667 (Atil); 2606.15621; llama.cpp docs | SNIPPET | nondeterminism of greedy serving, prompt cache and agent episodes: our F8 is NOT a standalone contribution |
| 2611.05650; 2606.08275; 2612.35807; 2610.17747; 2610.16661; 2610.38610; 2603.25001; DoVer 2512.06749; CHIEF 2602.23701; BLADE 2610.18780; 2608.22808; 2604.22708; 2606.14805; QXR 2601.13600 | SNIPPET | reporting standards, replay certificates, structural baselines, agent failure attribution; read before citing |
| Halpern and Pearl (2005), Halpern (2016) | not read | formal frame: our repair sets are minimal sufficient sets; but-for vs overdetermination explains when leave-one-out works |

## 3. Where our results agree or disagree with the literature
- Agree: both show early-hop healing (recovery at hop 1/2/3: ours 0.80/0.78/0.12, published 0.71/0.70/0.27; different model and corruption site); coverage reproduces the earliest-hop pattern (0.88/0/0.03 vs 0.91/0/0).
- Agree in direction: more corrupted passages, more failures (2609.09243 one-shot; our F11 agentic).
- Disagree: redundancy-breaks-attribution (2610.26401, 2507.04480, our own F2) does not appear in the agentic hop-3 substrate (F12: LOO 0.92). Hypotheses (untested): the agent is sensitive to a clean minority; hop 3 is terminal so repairs cannot re-route retrieval; copies are paraphrases of one sentence.
- Transfer: MRFR's slicing idea works in RAG with the read log as the graph (slice coverage 0.97, 3.14 probes), at hop 3.

## 4. Honest novelty ledger (after two search rounds per question)
| Claim | Verdict |
|---|---|
| set-valued minimal repair families; dependence-aware search; replay noise as a standalone finding | NOT SUPPORTED |
| redundancy breaks single-culprit attribution | NOT SUPPORTED as new; not reproduced in our agent |
| dose-response of corrupted copies in agentic RAG with exhaustive counterfactual repair tables and certified replay | PARTIALLY SUPPORTED (adjacent: 2609.09243 one-shot; AgenticRAG-FP single fault) |
| reading the agent's evidence-aggregation rule off exhaustive repair tables and relating it to which diagnosers work | PARTIALLY SUPPORTED (adjacent: 2510.22689, 2610.06192, CONFACT); thin, needs the full study |
| any method that beats a published baseline | NOT STARTED, and E1 shows no headroom at k=3 hop 3 |
