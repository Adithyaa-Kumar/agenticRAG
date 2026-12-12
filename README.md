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
    ├── docs\ROADMAP.md           phases, deliverable files, gates
    ├── notes\related_work.md     your comparison table (Phase 0 homework)
    ├── data\raw\                 downloaded datasets (git-ignored, tracked via manifests)
    ├── data\processed\           bundles, splits, cluster annotations we generate
    ├── models\gguf, models\hf    local weights (git-ignored)
    ├── refs\                     read-only reference repos (git-ignored)
    ├── manifests\                resources_manifest.json, smoke tests, run manifests (tracked)
    ├── src\rsets\                the research package: config.py, data.py, llm.py (+ phase modules later)
    ├── scripts\                  setup_resources.py, smoke_test.py, migrate_from_repairsets.py, phase scripts
    ├── tests\                    pytest suite (offline)
    ├── results\                  tables\ figures\ (tracked) cache\ raw\ (git-ignored)
    ├── reports\                  PHASE0_REPORT.md etc.
    ├── paper\                    manuscript sources
    └── logs\                     run logs (git-ignored)
```

## One-time migration from the old `repairsets` folder
Extract `rag.zip` so you get `C:\agenticRAG\rag`, close every VS Code window and terminal that is inside
`repairsets`, then:
```
cd C:\agenticRAG\rag
C:\agenticRAG\.venv\Scripts\Activate.ps1
python scripts\migrate_from_repairsets.py --dry-run
python scripts\migrate_from_repairsets.py
python scripts\setup_resources.py verify --no-hash
python -m pytest tests -q
git init ; git add . ; git status          # check nothing huge is staged, then commit
```
The migration moves (renames, no copying) `data\raw`, `models`, `refs`, `manifests`, keeps anything you edited in
`_legacy_extras\`, deletes the old folder and the old zip files, and never overwrites a file that differs.

## Daily commands (from C:\agenticRAG\rag, venv active)
```
python scripts\setup_resources.py check | list | download --optional | verify --no-hash
python scripts\smoke_test.py --model dev        # or primary
python -m pytest tests -q
```
Ollama holds its own copy of the LLMs (outside this folder). Models: `ollama pull qwen2.5:7b` and `ollama pull qwen2.5:3b`.
