# rag: set-valued failure attribution in parallel multi-agent RAG

`rag/` is the whole research project (code, data pointers, configs, results, paper). The virtual environment lives
next to it, outside git:

```
C:\agenticRAG\
├── .venv\                 Python 3.11 environment (never inside rag/)
└── rag\                   <- open THIS folder in VS Code; this is the git root
    ├── README.md  RULES.md  RESOURCES.md  requirements.txt  pytest.ini  .gitignore
    ├── .vscode\settings.json     interpreter = ..\.venv, pytest, PYTHONPATH=src
    ├── configs\
    │   ├── models.yaml           model aliases (primary/dev/replication/judge_dev) and decoding options
    │   └── gates\phase0.yaml     DRAFT pass/fail thresholds, committed BEFORE each phase's run
    ├── docs\ROADMAP.md, DECISIONS.md   phases and gates; decisions and findings
    ├── notes\related_work.md     your comparison table (Phase 0 homework)
    ├── data\raw\                 downloaded datasets (git-ignored, tracked via manifests)
    ├── data\processed\           bundles, splits, cluster annotations we generate
    ├── models\gguf, models\hf    local weights (git-ignored)
    ├── refs\                     read-only reference repos (git-ignored)
    ├── manifests\                resources_manifest.json, smoke tests, run manifests (tracked)
    ├── src\rsets\                the research package: config.py, data.py, llm.py (+ phase modules later)
    ├── scripts\                  setup_resources.py, smoke_test.py, p0_*.py, run_foundation.py, compare_models.py
    ├── tests\                    pytest suite (offline)
    ├── results\                  tables\ figures\ (tracked) cache\ raw\ (git-ignored)
    ├── reports\                  PHASE0_REPORT.md etc.
    ├── paper\                    manuscript sources
    └── logs\                     run logs (git-ignored)
```

## Run the foundation for a model (one command, resumable, safe to leave running)
```
python scripts\run_foundation.py --model primary        # qwen2.5:7b
python scripts\run_foundation.py --model replication    # llama3.1:8b (needs: ollama pull llama3.1:8b)
python scripts\compare_models.py                        # applies the pre-declared selection rule
```
Stages: clean accuracy (with evidence and closed-book) -> scorer review -> pipeline accuracy -> repeatability (uncached repeats) -> foundation gate.
A stage whose output already exists is skipped. If new (gold, prediction) pairs appear, the run stops with the pairs printed; label them in
`results/tables/scorer_review_ledger.csv` and rerun.

## Daily commands
```
python scripts\setup_resources.py check | list | download --optional | verify
python scripts\smoke_test.py --model dev
python scripts\foundation_gate.py --model primary
python -m pytest tests -q
```
Ollama keeps its own copy of the LLMs (outside this folder). Decisions and findings: `docs\DECISIONS.md`. Phases: `docs\ROADMAP.md`.
