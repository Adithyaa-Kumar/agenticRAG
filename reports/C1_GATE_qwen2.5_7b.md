# C1 GATE (agentic multi-hop RAG, MuSiQue-Ans dev, 3-hop)

model qwen2.5:7b | dataset sha256 15fa63794d18a94c | agent v1 | seed 0

sampled/tried 150 | usable (closed-book wrong, clean agent correct, swappable spans) 40

funnel: {"dev_questions": 2417, "eligible_3hop_verbatim": 759, "clean_wrong": 100, "closed_book_correct": 10, "usable": 40}

| config (faulty hops) | n | failed | absorbed | regimes (failed) | usable questions needed for >= 20 failed |
|---|---|---|---|---|---|
| hops 1 | 40 | 6 | 34 | {'unique_singleton': 6, 'unique_joint': 0, 'multiple': 0} | 134 |
| hops 2 | 40 | 8 | 32 | {'unique_singleton': 8, 'unique_joint': 0, 'multiple': 0} | 100 |
| hops 3 | 40 | 35 | 5 | {'unique_singleton': 35, 'unique_joint': 0, 'multiple': 0} | 23 |
| hops 1+2 | 40 | 12 | 28 | {'unique_singleton': 5, 'unique_joint': 3, 'multiple': 4} | 67 |
| hops 1+3 | 40 | 36 | 4 | {'unique_singleton': 32, 'unique_joint': 4, 'multiple': 0} | 23 |
| hops 2+3 | 40 | 36 | 4 | {'unique_singleton': 30, 'unique_joint': 6, 'multiple': 0} | 23 |
| hops 1+2+3 | 40 | 37 | 3 | {'unique_singleton': 28, 'unique_joint': 5, 'multiple': 4} | 22 |

**GATE DECISION: NO-GO** (GO = every cell has >= 20 failed trajectories)
