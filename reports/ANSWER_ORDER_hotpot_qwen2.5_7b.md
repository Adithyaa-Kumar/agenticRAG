# Answer order, final test, part hotpot

998 unused questions, qwen2.5:7b

| evidence | reader | all gold evidence | EM | F1 |
|---|---|---|---|---|
| paper's plain RAG | JSON, answer first (paper) | 74.1 | 57.9 | 65.4 |
| paper's best agent | JSON, answer first (paper) | 67.5 | 55.3 | 63.0 |
| paper's plain RAG | JSON, reasoning first | 74.1 | 56.9 | 65.0 |
| paper's best agent | JSON, reasoning first | 67.5 | 56.4 | 64.1 |
| plain RAG after PairRepair | JSON, answer first (paper) | 88.4 | 64.4 | 72.1 |
| plain RAG after PairRepair | JSON, reasoning first | 88.4 | 63.7 | 71.9 |

**3. THE AGENT'S EVIDENCE AGAINST PLAIN RAG'S, SAME PROMPT:** answer first -2.6 [-4.9, -0.3] HURTS; reasoning first -0.5 [-3.0, 2.2] NO DIFFERENCE SHOWN; change +2.1 [-0.5, 4.8]
**4. PAIRREPAIR ON PLAIN RAG:** answer first +6.5 [5.0, 8.1]; reasoning first +6.8 [5.1, 8.5]; change +0.3 [-1.2, 1.8]
order alone (reasoning first minus answer first): plain RAG -1.0 [-3.1, 1.0], agent +1.1 [-1.1, 3.3]

changes that did not fit: 0; unfinished answers: paper's plain RAG / paper 1, paper's best agent / paper 1, plain RAG after PairRepair / paper 1; empty answers: paper's plain RAG / paper 1, paper's best agent / paper 1, paper's plain RAG / reason 1, paper's best agent / reason 1, plain RAG after PairRepair / paper 1, plain RAG after PairRepair / reason 1
