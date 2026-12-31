# Nine agent configurations against plain RAG, same prompt

EM differences in points, 95% interval. Adjusted = (released configuration - released hybrid) + (our hybrid - our plain RAG with the agent prompt).

## exploration, Phase 3 questions: 1500

our plain RAG with the agent prompt 57.5, our hybrid 56.8; our hybrid minus the released one +1.3 [0.3, 2.3]

| configuration | released EM | as published: minus plain RAG with its own prompt | same prompt: adjusted difference | 99.4% interval | same prompt text |
|---|---|---|---|---|---|
| full agent | 53.9 | +10.9 [8.4, 13.3] | -2.4 [-4.5, -0.2] | [-5.4, 0.6] | 100% |
| hybrid search only (best) | 55.5 | +12.5 [10.1, 15.1] | -0.7 [-2.6, 1.2] | [-3.4, 2.1] | 100% |
| dense search only | 53.2 | +10.2 [7.7, 12.7] | -3.1 [-5.2, -0.9] | [-6.1, -0.1] | 100% |
| sparse search only | 53.1 | +10.1 [7.7, 12.6] | -3.1 [-5.3, -0.9] | [-6.3, -0.1] | 100% |
| no decomposition | 52.1 | +9.1 [6.6, 11.6] | -4.2 [-6.4, -1.9] | [-7.2, -1.2] | 100% |
| no reranker | 52.1 | +9.1 [6.6, 11.7] | -4.1 [-6.4, -1.9] | [-7.3, -0.9] | 100% |
| 1 step | 45.9 | +2.9 [0.5, 5.4] | -10.3 [-12.7, -7.9] | [-13.8, -7.0] | 100% |
| 2 steps | 53.5 | +10.5 [8.1, 12.9] | -2.8 [-4.9, -0.6] | [-5.8, 0.1] | 100% |
| 3 steps | 53.8 | +10.8 [8.4, 13.3] | -2.5 [-4.5, -0.3] | [-5.5, 0.5] | 100% |

(exploration, no verdict) **NO CONFIGURATION GAINS 2.0 EM OR MORE FROM ITS EVIDENCE: SUPPORTED**
worse than plain RAG at 99.4%: dense search only, sparse search only, no decomposition, no reranker, 1 step

## CONFIRMATION, other held-out questions: 998

our plain RAG with the agent prompt 57.9, our hybrid 55.3; our hybrid minus the released one +1.0 [0.0, 2.0]

| configuration | released EM | as published: minus plain RAG with its own prompt | same prompt: adjusted difference | 99.4% interval | same prompt text |
|---|---|---|---|---|---|
| full agent | 52.6 | +10.3 [7.1, 13.5] | -4.3 [-7.0, -1.8] | [-7.9, -0.6] | 100% |
| hybrid search only (best) | 54.3 | +12.0 [8.8, 15.2] | -2.6 [-5.0, -0.3] | [-6.0, 0.7] | 100% |
| dense search only | 54.2 | +11.9 [8.8, 15.0] | -2.7 [-5.1, -0.4] | [-6.1, 0.6] | 100% |
| sparse search only | 52.9 | +10.6 [7.3, 13.9] | -4.0 [-6.7, -1.3] | [-7.8, -0.2] | 100% |
| no decomposition | 52.6 | +10.3 [7.1, 13.6] | -4.3 [-6.9, -1.8] | [-8.1, -0.6] | 100% |
| no reranker | 50.3 | +8.0 [4.8, 11.2] | -6.6 [-9.4, -3.9] | [-10.4, -2.8] | 100% |
| 1 step | 45.3 | +3.0 [-0.3, 6.3] | -11.6 [-14.5, -8.8] | [-15.8, -7.6] | 100% |
| 2 steps | 52.6 | +10.3 [7.1, 13.6] | -4.3 [-7.0, -1.7] | [-7.9, -0.6] | 100% |
| 3 steps | 52.7 | +10.4 [7.2, 13.6] | -4.2 [-6.8, -1.6] | [-7.7, -0.5] | 100% |

**NO CONFIGURATION GAINS 2.0 EM OR MORE FROM ITS EVIDENCE: SUPPORTED**
worse than plain RAG at 99.4%: full agent, sparse search only, no decomposition, no reranker, 1 step, 2 steps, 3 steps

## Cost per question on the author's machine (released traces, 5,000 questions)

| system | model calls | median time, all | median time, answer | median time, decomposition |
|---|---|---|---|---|
| plain RAG | 1 | 0.5 s | 0.5 s | 0.0 s |
| no decomposition | 1 | 2.5 s | 2.4 s | 0.0 s |
| hybrid search only (best) | 2 | 5.6 s | 2.6 s | 2.9 s |
| full agent | 2 | 5.6 s | 2.6 s | 2.9 s |

The decomposition call is not in the released call log; its time and the code (agent/decomposer.py) show it. Plain RAG is faster partly because its prompt asks for a short text, not JSON. PairRepair adds no model call.

Rule: reports/NINE_AGENTS_RULES.md
