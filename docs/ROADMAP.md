# Roadmap, phase gates and module map

Every phase ends with a numeric gate stored in `configs/gates/` and a report in `reports/`.

| Phase | Question | New modules (src/rsets) | Scripts / outputs | Gate |
|---|---|---|---|---|
| R1 resources | Is everything downloaded and valid? | config, data | `setup_resources.py verify` | RESOURCE GATE PASS |
| R2 backend | Is the LLM deterministic and fast enough? | llm | `smoke_test.py` -> manifests/smoke_*.json | determinism PASS, speed measured |
| 0 feasibility | Does set-valued ambiguity exist in a real pipeline? | pipeline (specialists + arbiter), faults (certified-span injection), repair_sets (enumeration with cache), bundles | `p0_build_bundles.py`, `p0_run.py` -> reports/PHASE0_REPORT.md | gates/phase0.yaml |
| 1 benchmark + baselines | How do single-fault diagnosers fail under dependence? | diagnosers (LOO, LLM judge, frozen-hop, sampled Shapley), metrics | `p1_*.py` -> results/tables | baselines reproduced with CIs |
| 2 method | Do cluster-level group-testing searches find minimal repair sets cheaper? | search (ddmin-style), clusters | `p2_*.py` | beats baselines on probes and set-F1 |
| 3 deployable | Does it survive without gold answers and with induced clusters? | clusters (embedding + NLI), verifier | `p3_*.py` | degradation quantified |
| 4 replication | Does it hold on a second model and dataset? | (configs only) | `p4_*.py` | effect holds or limits stated |
| 5 analysis | Which claims survive significance tests and error analysis? | stats | results/figures | every claim has a CI |
| 6 writing | Submittable manuscript | | paper/ | submitted, Zenodo DOI, arXiv |

Conventions: scripts named `pN_*.py`; each run writes a manifest (model tag, data hashes, git commit, seeds, config path)
to `manifests/`; all LLM calls go through `rsets.llm.CachedLLM`.
