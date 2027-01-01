# Answer order, final test, part hotpot

998 unused questions, llama3.1:8b

| evidence | reader | all gold evidence | EM | F1 |
|---|---|---|---|---|
| paper's plain RAG | JSON, answer first (paper) | 74.1 | 51.0 | 60.9 |
| paper's best agent | JSON, answer first (paper) | 67.5 | 50.6 | 60.3 |
| plain RAG after PairRepair | JSON, answer first (paper) | 88.4 | 55.7 | 65.3 |

**M1. NO GAIN FROM THE AGENT'S EVIDENCE, SAME PROMPT: SUPPORTED**   agent minus plain RAG -0.4 [-2.7, 1.9] (needs the upper end below +2.0)
**M2. PAIRREPAIR ON PLAIN RAG: PASS**   +4.7 [3.3, 6.2] (needs at least +2.0, interval above 0)

Rules: reports/SECOND_MODEL_RULES.md

changes that did not fit: 0; unfinished answers: paper's plain RAG / paper 3, paper's best agent / paper 1, plain RAG after PairRepair / paper 1; empty answers: paper's plain RAG / paper 3, paper's best agent / paper 1, plain RAG after PairRepair / paper 1
