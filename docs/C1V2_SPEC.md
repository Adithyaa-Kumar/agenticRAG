# C1 v2 SPEC (pre-registered 2026-12-23, before any v2 model call)
Why: c1_read.py showed the v1 paragraph-corruption agent absorbs hop-1/2 faults (0.85 / 0.74 absorbed even when the paragraph was read) and only hop 3 is decisive, so the minimal-repair family is almost always {hop 3}. A set-valued method has nothing to win on.
Design change: the agent no longer re-reads raw passages. Each search is followed by a reader call that writes ONE note; later turns see only question + notes. A fault on hop h replaces the hop answer by a shape-matched swap inside every note that contains it (a consistent wrong belief). Restore = that hop's notes are left clean. Everything else (MuSiQue 3-hop, BM25 over the question's 20 paragraphs, 7 configs, <= 8 distinct runs per question, exhaustive states, analyze()) is unchanged. Limitation: v0 swaps are surface-shape matched, not NER; faults are injected into LLM-written notes, so this is an intervention benchmark, not natural failures (disclose).
Gate (all three must hold; thresholds fixed here, in configs/c1v2.yaml):
1. structure rate >= 0.30: among FAILED k>=2 bundles pooled, share whose regime is unique_joint or multiple (v1 reference ~0.07).
2. >= 20 failed k>=2 bundles pooled (otherwise the rate is not readable; then extend n, do not reinterpret).
3. each single fault applies (hop answer found in a note) in >= 80% of usable questions.
Decision: PROPAGATION-OK -> Stage 2 baselines on this benchmark. NOT-OK -> C1 stops; next candidate is the MultiHop-RAG bundles (user decision). No tuning of prompts, swaps or thresholds after seeing results; a changed agent is a new version with a new spec.
Run: python scripts\c1v2_probe.py --model primary   (n=80 tried, ~20-30 min, resumable; Ollama must be up)
