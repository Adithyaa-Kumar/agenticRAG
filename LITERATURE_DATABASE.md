# LITERATURE_DATABASE (verified = full text read; others abstract-only, unverified)
| Work | Access | Method | Overlap | Distinction / open limitation |
|---|---|---|---|---|
| Pothuru, AgenticRAG-FP, arXiv:2608.20627 | FULL | single-fault attribution in agentic RAG (LOO/judge style); no license | closest benchmark/task | single fault; no redundancy-aware set target; verify exact baselines in notes/related_work.md |
| EDGE, arXiv:2609.01360 | FULL | failure attribution method | attribution under multi-agent | not set-valued / dependence-controlled; confirm from paper |
| Doctor-RAG 2604.00865 | abstract | RAG failure diagnosis | diagnosis | unverified |
| EMFA 2610.11600 | abstract | multi-agent failure attribution | attribution | unverified |
| Who&When 2505.00212 | abstract | agent failure attribution benchmark | benchmark | single decisive error assumption |
| ContextCite, Shapley/TMC-SHAP/KernelSHAP, CAMA, MeClear, AttriBoT | NOT YET RE-CHECKED | context attribution / group attribution | group-wise attribution is the main novelty threat | needs one search round each: do they handle redundant evidence with minimal sets? |
Novelty verdict so far: PARTIALLY SUPPORTED (hypothesis only). Required revalidation: group/cluster attribution (ContextCite, Shapley-family) and minimal-explanation literature (ddmin, minimal sufficient sets). Do not claim "never studied".
