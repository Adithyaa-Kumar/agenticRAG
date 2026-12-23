# RESET PLAN (2026-12-23): inspect -> clean -> digest -> reproduce published baselines -> innovate
Rule for this plan: no patch chains. One stage = one command + one gate. Stages are in order; a stage is not started before the previous gate is read.

## Stage 0 - Inspect, clean, digest (housekeeping; no research content changes)
python scripts\housekeeping.py inventory        sizes, largest files, tracked zips
python scripts\housekeeping.py plan             DRY RUN list
python scripts\housekeeping.py apply            moves root patch zips + 5 superseded diagnostics to ..\_archive\<stamp>\, removes caches; undo with `restore <stamp>`
python scripts\digest.py                        writes docs\PROJECT_DIGEST.md (git history, decisions, experiments, report headlines, tables, configs)
Protected (never touched): data/raw, models, refs, manifests, reports, results/tables, results/cache, notes, .git, .venv.

## Stage 1 - What the field has already established (gap map) - done in docs/GAP_ANALYSIS.md, extended here
Closed by others: set-valued minimal repair families (MRFR/GCJR 2608.29228, AUDITA, CausalLoss-Fin); hop-depth collapse of coverage diagnosis (AgenticRAG-FP); LLM prompting baselines All-at-Once / Step-by-Step / Binary Search (Who&When) and their successors (CHIEF, DCFA, BLADE, DeFA, EMFA); LOO/Shapley/linear-surrogate context attribution and its redundancy caveat (ContextCite, AttriBoT).
Declared unfinished by the papers themselves: probe-order and budgeted replay (AgenticRAG-FP future work), repair loop at scale (EDGE), replay noise (EDGE, MRFR), multi-error corpora (EDGE).

## Stage 2 - Reproduce published method families as baselines on OUR benchmark (C1 data: MuSiQue 3-hop agentic RAG, exhaustive restore-state truth)
We cannot reproduce paper numbers exactly (different models, closed or long-context data); we re-implement each method family, say so, and test the paper's QUALITATIVE claim on our data. Disagreements are findings.
| Family | Source | Our implementation | Claim to check |
|---|---|---|---|
| coverage / earliest-hop | Doctor-RAG, AgenticRAG-FP | blame the earliest hop whose paragraph was read | high at hop 1, ~0 later; behaves as earliest-hop rule |
| LLM judge on trace | AgenticRAG-FP, Who&When All-at-Once | Qwen 7B reads the trace, names the faulty hop(s) | 0.25-0.48 at deep hops |
| Step-by-Step / Binary Search | Who&When | same 7B, step-wise and bisecting prompts over trace steps | agent-level: all-at-once > binary > step-by-step; step-level reversed |
| frozen-hop counterfactual repair | AgenticRAG-FP (Propagation-Aware) | restore one hop, keep later steps fixed | ~ judge-level at deep hops |
| suffix regeneration | AgenticRAG-FP | restore one hop, re-run the agent | lower than frozen-hop |
| leave-one-out / Shapley | AttriBoT, Data Shapley | already built (Phase 1) | degrade under redundancy |
| exhaustive and single-event replay | MRFR | oracle table lookups | single-event misses jointly necessary repairs |
Gate: every method runs on the same bundles, same metrics (exact set, recall, valid, calls), paired bootstrap by question. Output: one report, reports/BASELINES_C1.md. Prerequisite: the C1 run with enough failed cases per cell (Stage 2a: python scripts\c1_gate.py --model primary --n 600, Ollama up, ~80 min, resumable).

## Stage 3 - Innovate (decide only after Stage 2 numbers)
Seed taken from AgenticRAG-FP's own future work (probe-order, budget): BUDGETED COUNTERFACTUAL PROBING FOR SET-VALUED DIAGNOSIS - given a call budget B, which fault subset should be replayed next? Prior from a cheap source (judge ranking, hop depth, read/not-read), update from replay results, return the family of minimal repair sets with an explicit accuracy-vs-calls frontier. Evaluate against fixed-order probing and the baselines above (paired, by question).
Why it can be new: MRFR searches with graph structure and no budget curve; AgenticRAG-FP names probe order/budget as future work and does not run it; set-valued targets in real agentic RAG are unexplored. Why it may fail: if early-hop faults are mostly bypassed (c1_read.py pending), the structure is too trivial; if replay noise is high, order matters less than repeats. Gate: frontier beats fixed-order probing with paired CI excluding 0 on >= 2 fault counts; otherwise report negative and stop.
