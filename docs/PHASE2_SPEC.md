# PHASE 2 SPEC v1 (pre-registered; commit BEFORE running scripts/p2_search.py)
Date 2026-12-22. Data: stress scale enumeration (D0-D3, qwen2.5:7b, pipeline v4, scorer v3). Everything runs as lookups; no model calls.

## 1. Task and semantics
Unchanged from PHASE1_SPEC section 1: oracle correction of fault units; target = family of ALL inclusion-minimal repair sets M over |F| <= 6 units. A method sees a bundle only through `Oracle.ok(S)` and is charged per distinct restore configuration (calls).

## 2. Methods (all return a family)
- Phase 1 references: loo_restore, shapley_b10 (unchanged).
- loo_pairs: singletons, then pairs containing no repairing singleton. (strong simple set-valued baseline)
- levelwise: Apriori-style; tests every set with no repairing proper subset. Exact with no monotonicity assumption. (strong exact baseline)
- ddmin_one: Zeller-Hildebrandt ddmin on the restore set. ONE 1-minimal set (control for "delta debugging alone").
- ddmin_enum: ddmin + exclusion branching (every other minimal set misses a unit of any found one). Exact when repair is monotone. Initial chunks: even halves.
- cluster_ddmin_enum (PROPOSED): ddmin_enum whose initial chunks are dependence clusters. In this benchmark every copy shares one claim, so claim-level clusters are degenerate; Phase 2 therefore clusters fault units by the specialist slice that reads them (observable, no labels). Induced semantic clusters are Phase 3.
- random_cluster_ddmin_enum (control): same cluster sizes, units assigned at random.
Honest scope: the search recovers all minimal sets from a handful of oracle calls ONLY because repair is (mostly) monotone; the contribution is the set-valued target plus calls, not a new algorithm class. ddmin-with-exclusion is known as minimal-subset enumeration (MARCO / MUS style); we cite it as such.

## 3. Metrics
As Phase 1 (exact, recall, valid) plus calls. Reported on all failed bundles, on monotone bundles only (repair monotone in the restored set, checked on the exhaustive table) and on non-monotone bundles as a diagnostic. Query-level paired bootstrap, 10,000 resamples, seed 0.

## 4. Fixed before the run
Slice-cluster definition above; Shapley B = 10, seed 0; random-cluster seed 0; no tuning of any method after seeing results.

## 5. Hypotheses and gates
- H4: cluster_ddmin_enum exact on monotone bundles >= 0.90 at D2 and at D3; and exact minus LOO exact at D3 has lower bound > 0.
- H5a: mean calls at D3 <= 32 (half of brute force 64). H5b: calls minus calls of shapley_b10 AND of levelwise at D3: upper bound < 0.
- H6 (cluster ablation): calls(cluster_ddmin_enum) minus calls(ddmin_enum) and minus calls(random_cluster_ddmin_enum), D2+D3 pooled, upper bound < 0. If H6 fails the claim "dependence-aware" is DROPPED and the method is reported as plain set-valued ddmin enumeration.
Outcome mapping: H4+H5 pass = efficiency + accuracy claim supported on this benchmark; H4 pass only = accuracy claim; otherwise report as is. Passing here does not support generalisation: clusters are slice-based, F is given (not detected), repair uses oracle correction, D3 covers 44 of 66 queries.

## 6. Known limits to state in the paper
F (which units are faulty) is given; non-oracle repair and induced clusters are Phase 3. Repair outcomes come from one 7B model with non-bit-exact greedy decoding (label stability 0.90, n=20).
