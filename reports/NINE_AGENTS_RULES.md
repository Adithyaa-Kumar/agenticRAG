# Does any of the paper's nine agent configurations find better evidence than plain RAG? (rule fixed 2026-12-30)

**Why.** Phase 3 swapped prompts for one configuration only (hybrid, the best). The released data of arXiv 2606.21553 holds the answers of all nine, and all nine use the same agent prompt (checked, 100% of the Phase 3 questions). No model call is needed.

**Machine offset.** Our rerun of the same system scores a little higher than the released answers (hybrid +1.3 [0.3, 2.3] on the Phase 3 questions). Comparing released agents with our plain RAG would be unfair to the agents. So every difference is built from two differences, each within one machine:
(released configuration - released hybrid) + (our hybrid - our plain RAG with the agent prompt).

**Seen before this rule.** The unadjusted version on the 1,500 Phase 3 questions: differences from -11.6 to -2.0 EM, none above 0. That set is exploration.
**Confirmation.** The 998 other held-out questions (part hotpot of attempt 4). Known there: hybrid against plain RAG, -2.6 [-4.9, -0.3]. Not looked at: the other eight.

**Verdict.** SUPPORTED if, on the 998 questions, the upper end of the 95% interval is below +2.0 EM for all nine (our bar for a gain that matters). Otherwise NOT SUPPORTED, and the configurations that miss are named. "Worse than plain RAG" is claimed for a configuration only if its interval stays below 0 at 99.4% (nine tests).

**Limits.** One paper, one model, one dataset. Answers of the eight other configurations were made on the author's machine. The offset is assumed to be the same for all agent configurations.
