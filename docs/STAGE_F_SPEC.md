# STAGE F SPEC (pre-registered 2026-12-24, before any hop != 3 run and before any k = 4 run). Commit this file before running anything below.
Context (observed, hop 3, k <= 3; these numbers were seen BEFORE this spec, so they are not confirmatory): E-tau on Stage D: failed k=3 n=37: tau = 1 in 35, tau = 2 in 1, tau = 3 in 1; classes any_clean 0.38, some_singletons 0.57, joint 0.05 (k=2: 0.38 / 0.50 / 0.12); LOO exact 14/14, 20/21, 0/2 within classes; a copy repairs alone in 0.72 of cases when it was read in the all-corrupt run and 0/8 when it was not; per-copy repair-alone rate c0 0.76, c1 0.68, c2 0.57.
Reading: at hop 3 the agent applies an any-read-clean-copy rule; the joint share did not grow from k=2 to k=3. The new data below (k=4, hops 1 and 2) are confirmatory for H1-H4.

## What changes in the code (tests: 162 passed)
enumerate_redundant(hop=h, copies=c): the duplicated paragraph is the hop-h supporting paragraph (default 3); original + (c-1) validated mirrors, up to 5 copies; mirrors from ordinal 3 on may not duplicate an earlier mirror; the record now stores the clean and corrupted copy texts (needed for the data release). Defaults reproduce Stage D exactly (cache keys unchanged for ordinals 1-2).
scripts/stage_d.py --hop --copies; outputs for non-default settings carry the suffix _h{hop}_c{copies}. Runs with fewer than 30 valid questions print PILOT-ONLY, not a gate decision, plus seconds per valid question and the projected hours for 40.
scripts/stage_e_offline.py --src --primary k; scripts/stage_e_tau.py --src: both handle any k >= 2.

## F1 pilots (timing and yield), about 1 h each by estimate
python scripts\stage_d.py --model primary --hop 2 --copies 3 --n 40 --target 10
python scripts\stage_d.py --model primary --hop 1 --copies 3 --n 40 --target 10
Rules (fixed now): R1 cost: projected hours for 40 valid <= 6 -> full run with target 40; 6-10 -> target 30; > 10 -> stop that hop and report the yield. R2 yield: failed k=3 bundles >= 4 of the 10 valid -> full run; fewer -> do not run the full study at that hop; report 'redundant corruption at hop h is mostly absorbed' with a Wilson interval.
Full run = the same command with --n 250 --target 40 (or 30 by R1); the pilot is a cached prefix of it.

## F2 k=4 at hop 3 (about 2-3 h by estimate; reuses every cached state)
python scripts\stage_d.py --model primary --hop 3 --copies 4 --n 250 --target 40

## F3 analysis (offline)
python scripts\stage_e_offline.py --src results\tables\stage_d_enum_<slug>.jsonl --primary <k>
python scripts\stage_e_tau.py --src results\tables\stage_d_enum_<slug>.jsonl

## Hypotheses and how each is decided (all thresholds fixed now)
H1 (aggregation threshold grows with copies): supported iff at k=4, hop 3, the share of failed bundles with tau >= 2 has a 95% CI lower bound above 0.05 (the k=3 point estimate). Otherwise: any-read-clean-copy holds up to 4 copies.
H2 (copy identity): supported iff the paired bootstrap CI of (c0 repairs alone) - (c_{k-1} repairs alone) excludes 0, at any k >= 3 with >= 30 failed bundles.
H3 (path dependence at non-terminal hops): supported at hop h in {1, 2} iff, among failed k=3 bundles, the read-set-slice coverage of the true family has a point estimate < 0.80 (the original E1c prediction), n >= 15 failed bundles.
H4 (LOO tracks structure): reported, not gated: LOO exact within each class and overall at every setting.

## Stop rule
If hop 1, hop 2 (when R1/R2 allow them) and k=4 all give tau = 1 in >= 90% of failed bundles, slice coverage >= 0.90 and LOO exact >= 0.85, the conclusion is 'any-read-clean-copy rule, cheap probes suffice, robustly across hop depth and up to 4 copies'; further model time goes only to a second model, and the write-up is a negative-results / dose-response paper. No method claim is made in any branch unless a policy beats levelwise at equal probes with a CI excluding 0 on two settings (the Stage E rule).

## Reporting
Every table prints n questions, n bundles, floors, the 0.5% replay residual, 'single model, single dataset unless a second model is added, agent v1, LLM-made mirrors disclosed'.
