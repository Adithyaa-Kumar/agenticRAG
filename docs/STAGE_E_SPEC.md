# STAGE E SPEC (pre-registered 2026-12-24, BEFORE any Stage E code or analysis). Commit this file before running anything.
Precondition met: STAGE-D-PASS (40 valid questions; 53 failed k>=2 bundles; non-trivial share 0.849; best structural floor 0.38).

## Data and unit of analysis
Input: results/tables/stage_d_enum_qwen2.5_7b__fresh.jsonl (read-only). State = set of restored copies; outcome = agent answer correct. Free states: all-corrupt (known fail), all-restored (clean run, known correct). Probe = one unknown state: 2^k - 2 of them (6 at k=3, 2 at k=2).
Independence: rows k=2 and k=3 of one question share runs (k=2 is nested in k=3), so the question is the cluster. All CIs = cluster bootstrap over questions, 10,000 resamples, seed 0. PRIMARY cell = failed k=3 bundles; SECONDARY = failed k=2. The pooled k>=2 number (n=53) is reported only because Gate D used it; it double-counts questions and is never the headline.
Zero model calls in E1.

## E1 (offline, minutes). Methods scored on exact minimal-family match against exhaustive truth
Single-culprit / scoring baselines (probe-free given the full table): LOO-restore, Shapley over all states, structural floors (all_copies, first, last, all_singletons, read_set).
Set-search policies (run to completion; unobserved states = fail; superset pruning only):
 levelwise-index (earliest copy first), levelwise-reverse, levelwise-read-first (copies read in the all-corrupt run first), loo_pairs, ddmin_enum,
 GCJR-style (reimplemented from the full text of 2608.29228: test empty; all singletons; pairs that contain no successful singleton; stop at size 2; memoised) with candidate domain D = (a) all copies, (b) the read-set slice of the all-corrupt run (the RAG analogue of the paper's backward slice),
 monotone-border policy (assumes restoring more never hurts; probes only to certify minimal-true and maximal-false states).
Notes: GCJR's graph screening prunes nothing here (all copies converge on the hop-3 answer), so GCJR-(a) = levelwise q<=2. Its q<=2 bound makes it provably incomplete when a minimal set has size 3. Order inside a level cannot change the probe count of an exact levelwise policy; order matters only under truncated budgets. Budget curves therefore report exact-family accuracy at b = 1..2^k-2 probes.

## E1 gates (thresholds fixed now; a miss is reported, never tuned)
E1a headroom: mean over failed k=3 bundles of (X - B)/X >= 0.25, X = 2^k - 2 unknown states, B = minimum probes needed by any policy that assumes monotone repair (|minimal sets| + |maximal failing sets| among unknown states). If this fails the probe-frontier claim is untestable at k=3 -> E2 is required before any RQ3 claim.
E1b single-culprit collapse: LOO exact-family <= 0.60 on failed k=3 (point estimate, CI reported).
E1c slice coverage (hypothesis, reported either way): share of failed bundles whose true family lies inside the read-set-slice domain with q<=2. Prediction < 0.80 (repair re-routes retrieval, so the failing trace misses copies; this is the RAG form of MRFR's stated hidden-edge limitation).
E1d method claim (our hypothesis; wording fixed 2026-12-24 before any data was analysed, replacing a version that compared b = 2 and 3 probes, which cannot differ at k=2 where only 2 states are unknown):
 primary comparison = levelwise-read-first vs levelwise-index (earliest copy first); secondary = the same two orderings inside the monotone-adaptive policy.
 statistic = AUC of the budget curve = mean exact-family accuracy over b = 1 .. X-1 probes (X = 2^k - 2), paired per bundle (one bundle per question per k, so the question is the cluster).
 pass = 95% bootstrap CI of (AUC_read - AUC_index) excludes 0, positive, at BOTH k=2 (n~16, low power; a miss through low power still counts as a miss) and k=3. Fail -> no method claim.
Decision: E1a and E1d pass -> E2 optional robustness. E1a fails -> E2 (below). E1d fails -> measurement contribution only (RQ1, RQ2, E1b, E1c).

## E2 (model calls, only if triggered): k=4
Same 40 questions; one more validated mirror (new ordinal, same NLI >= 0.80 gate), 8 extra states per question reusing the cache. Rough estimate 2-3 h on this machine (derived from Stage D's 14107 s; uncertain). Gates E1a-E1d re-run at k=4 (X = 14).

## Reporting rules
Every table prints: n questions, n bundles, the structural floor, the 0.5% replay residual, 'single model, single dataset, agent v1, LLM-made mirrors (disclosed)'. No claim beyond what a passed gate supports.
