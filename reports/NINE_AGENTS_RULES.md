# Does any of the paper's nine agent configurations find better evidence than plain RAG? (rule fixed 2026-12-30)

**Why.** Phase 3 swapped prompts for one configuration only (hybrid, the best). The released data of arXiv 2606.21553 holds the answers of all nine, and all nine use the same agent prompt (checked, 100% of the Phase 3 questions). No model call is needed.

**Machine offset.** Our rerun of the same system scores a little higher than the released answers (hybrid +1.3 [0.3, 2.3] on the Phase 3 questions). Comparing released agents with our plain RAG would be unfair to the agents. So every difference is built from two differences, each within one machine:
(released configuration - released hybrid) + (our hybrid - our plain RAG with the agent prompt).

**Seen before this rule.** The unadjusted version on the 1,500 Phase 3 questions: differences from -11.6 to -2.0 EM, none above 0. That set is exploration.
**Confirmation.** The 998 other held-out questions (part hotpot of attempt 4). Known there: hybrid against plain RAG, -2.6 [-4.9, -0.3]. Not looked at: the other eight.

**Verdict.** SUPPORTED if, on the 998 questions, the upper end of the 95% interval is below +2.0 EM for all nine (our bar for a gain that matters). Otherwise NOT SUPPORTED, and the configurations that miss are named. "Worse than plain RAG" is claimed for a configuration only if its interval stays below 0 at 99.4% (nine tests).

**Limits.** One paper, one model, one dataset. Answers of the eight other configurations were made on the author's machine. The offset is assumed to be the same for all agent configurations.

## Result (2026-12-30, 998 questions, reports/NINE_AGENTS.md): SUPPORTED
None of the nine configurations gains from its evidence: adjusted differences from -11.6 (1 step) to -2.6 (hybrid), highest upper end -0.3. As published the same nine looked +3.0 to +12.0 better. Seven are worse than plain RAG at 99.4%: full agent, sparse search, no decomposition, no reranker, 1 step, 2 steps, 3 steps. On the 1,500 exploration questions five were (dense, sparse, no decomposition, no reranker, 1 step); **four are worse in both sets: sparse, no decomposition, no reranker, 1 step.** Name only these four as worse; for the others say "no gain".

**Added after the result, evidence only, 2,500 questions: is it the number of passages?** The agents hand over 5.0 (no decomposition, 1 step) or 8.1 to 8.4 passages on average, plain RAG 10. Plain RAG cut to the same number for every question still holds complete evidence more often than all nine:
| Configuration | Agent | Plain RAG, same number | Difference |
|---|---|---|---|
| hybrid | 68.5 | 71.4 | -2.9 [-4.6, -1.3] |
| dense | 66.1 | 71.6 | -5.5 [-7.1, -4.0] |
| full | 62.8 | 71.6 | -8.7 [-10.5, -6.9] |
| 3 steps | 62.8 | 71.6 | -8.8 [-10.6, -7.0] |
| sparse | 61.3 | 71.6 | -10.3 [-12.2, -8.4] |
| 2 steps | 61.0 | 71.5 | -10.4 [-12.3, -8.6] |
| no decomposition | 53.6 | 65.2 | -11.6 [-13.6, -9.6] |
| no reranker | 54.8 | 71.5 | -16.7 [-18.7, -14.6] |
| 1 step | 23.2 | 65.2 | -41.9 [-44.1, -39.7] |
