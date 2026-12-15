# Working rules (v3)

**Roles.** You own the research decisions; I guide, review, and write code you read and adapt. Where a step needs judgement I cannot get
from you (for example labeling), I do it under a written policy and disclose it (docs/DECISIONS.md).

**Setup.** Windows, PowerShell for running, VS Code for editing. Parent `C:\agenticRAG` holds only `.venv\` and `rag\`
(the project, VS Code workspace, git root). Activate `C:\agenticRAG\.venv\Scripts\Activate.ps1`, run everything from `C:\agenticRAG\rag`.

**Process.** One patch per milestone, applied with one command, verified by one gate. No patch chains: if a script misbehaves it is rewritten whole,
with the same functionality. Install problems: one retry, then the documented fallback. Every script prints enough to diagnose a surprise on its first run.

**Code.** Deterministic by default (greedy decoding, seeds), every LLM call through `rsets.llm.CachedLLM`, every output file tagged with the model slug,
a unit test for each pure function, manifests record model digest, Ollama version, data hashes, scorer version.

**Science hygiene.**
- Gates and metrics go into `configs/` and are committed before the run that tests them; thresholds set after seeing a baseline are labeled as sanity checks.
- Any change to a scorer or rule is checked on the whole population, not a sample, when the data allows it.
- Paper claims are labeled read-in-full / abstract-only / from-memory; never copy code from unlicensed repos; negative results are reported.
