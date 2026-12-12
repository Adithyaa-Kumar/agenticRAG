# Working rules (v2)

**Roles.** You run the research and own every decision; I guide, review, and write starter code you read and adapt.
After each step I ask you to explain the result in your own words before we move on.

**Setup.** Windows, PowerShell for running, VS Code for editing.
Parent `C:\agenticRAG` holds only `.venv\` (Python 3.11.9, torch 2.6.0+cu124) and `rag\` (the project, VS Code workspace, git root).
Activate with `C:\agenticRAG\.venv\Scripts\Activate.ps1`, run everything from `C:\agenticRAG\rag`.

**Every step has the same shape.** Goal, why it matters for the paper, files to create (exact paths), commands,
expected output, a pass/fail gate with numbers, and what to paste back to me.

**Code.**
1. Check uploaded zips, my sandbox, and your repo for existing code before writing anything new.
2. Deterministic by default: greedy decoding, fixed seeds, every LLM call through `rsets.llm` with the disk cache.
3. One module, one job, a unit test for each pure function, manifests for every run (model, data hash, git commit, seeds).
4. Debugging: one targeted fix attempt, then rewrite the whole file with identical functionality (nothing dropped). No patch chains.
5. Install problems: one retry, then take the documented fallback (e.g. Ollama instead of a CUDA wheel build).

**Science hygiene.**
- Gates and metrics go into `configs/` and are committed **before** the run that tests them.
- Label every claim from papers as read in full, abstract only, or from memory. Verify before citing.
- Never copy code from unlicensed repos; reimplement and cite.
- Negative results are reported, not tuned away.
