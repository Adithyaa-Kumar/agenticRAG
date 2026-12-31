# Both claims with a second reader, llama3.1:8b, on HotpotQA (rules fixed 2026-12-30, before any llama answer on these questions)

Same 998 held-out questions, evidence and prompt (answer first) as the confirmed qwen2.5:7b test. Three arms: evidence of the paper's plain RAG, evidence of its best agent, plain RAG after PairRepair. 2,994 calls at most.
- M1, agent minus plain RAG with the same prompt: SUPPORTED if the upper end of the 95% interval is below +2.0 EM, else NOT SUPPORTED.
- M2, PairRepair minus plain RAG: PASS at +2.0 EM or more with the interval above 0, else FAIL.
Both are reported whatever they show. Already known: with llama3.1:8b PairRepair gave +3.4, +1.5 (below the bar) and +4.3 on 2Wiki and -0.2 on MuSiQue.
Limit: the agent's searches were written by qwen2.5:7b in the released study; only the reader changes here.
