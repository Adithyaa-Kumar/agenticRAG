# PHASE 1 SPEC v1 — baselines and scoring (written BEFORE any baseline code; commit before running)
Changes after results are seen require a new version (v2, ...) with the reason logged in DECISION_LOG.md. Thresholds below were chosen after seeing the pilot (LOO success .38 / .20 at D1 / D2); this is disclosed.

## 1. Intervention semantics (fixed for the whole benchmark)
- A *fault unit* is an evidence unit whose text was corrupted (`corrupt` != None in the bundle). A *state* S is the set of fault units that are **restored** (corrupt text replaced by the original clean text). All other units stay as in the bundle.
- A **repair set** is a state S with pipeline-correct(S). It is **inclusion-minimal** if no proper subset is also correct. Minimum-cardinality sets are a subset of the minimal sets and are reported separately (`min_card`).
- This is an **oracle correction** intervention: the clean text is known to the benchmark. Removal is NOT used, because in D0 the only answer-bearing fact is the faulty one and removing it removes the answer. A deployable repair operator (an LLM rewrite of a unit) is Phase 3, not Phase 1.
- Ground truth for a bundle: M = all inclusion-minimal repair sets from the stored exhaustive enumeration (`results/tables/p0_enum_*`). Only bundles with status `failed` are scored. `base_fail` and `absorbed` are counted and reported, not scored.

## 2. What each method outputs
Every method outputs a **family** P of unit-sets (possibly empty = "no answer"), plus the number of distinct pipeline configurations it needed (section 5).
| Method | Definition (frozen) | Output |
|---|---|---|
| LOO-restore | restore one fault-candidate unit at a time; blame u iff pipeline-correct({u}) | P = {{u} : u blamed}; empty if none |
| Shapley-B10 | permutation-sampling Shapley, B = 10 seeded random permutations of the candidate units, value v(S) = 1 if pipeline-correct(S) else 0; then greedy: add units in descending Shapley value until correct | P = {that single set}; plus the score vector for ranking metrics |
| LLM-judge | one call to the study model (qwen2.5:7b): prompt = question, the units of the faulty state with ids, the pipeline answer and the gold answer; asks for the ids to be corrected. Prompt text frozen in `configs/judge_prompt.txt` before the run | P = {set of ids returned}; invalid ids dropped |
| Predict-all | every fault-candidate unit | P = {F} |
| Random-single | one uniformly random unit (seed 0) | P = {{u}} |
| Exact-Shapley (reference only) | Shapley from the full table | ranking only, not a competitor |
Candidate units = all fault units of the bundle (oracle candidate set) in Phase 1. Searching over ALL units without knowing F is Phase 3.
**Frozen-hop collapses.** In this topology each slice holds at most one fault unit, so slice-level counterfactuals equal LOO-restore. It is not reported as a separate baseline (stating this avoids a duplicate row that looks like extra evidence).

## 3. Metrics per bundle (family P vs ground truth M)
- `exact`: P == M as sets of sets (primary).
- `recall` = |P ∩ M| / |M|; `precision` = |P ∩ M| / |P| (0 if P is empty); `f1` over the two.
- `unit_f1`: F1 between the union of sets in P and the union of sets in M (permissive).
- `valid`: fraction of sets in P whose restoration is pipeline-correct (does the proposed repair work?).
- `min_card_hit`: P contains at least one minimum-cardinality set of M.
- `singleton_ok` (regime unique_singleton only): P == M.
Aggregates: per tier (D0/D1/D2) and per regime (unique_singleton / unique_joint / multiple), mean over bundles.

## 4. Statistics
- Unit of resampling = query (the three tiers of one query share evidence). Paired query-level bootstrap, 10,000 resamples, seed 0, 95% percentile intervals for every mean and every method difference. Wilson intervals for single proportions.
- No significance tests against thresholds without intervals. Cells with < 20 scored bundles are flagged.

## 5. Cost accounting
- **Pipeline calls** = number of distinct (question, slice-texts) configurations a method evaluates (equivalently, cache misses with a fresh cache). Brute force over fault units costs 2^|F| (D0 2, D1 4, D2 8).
- Methods are run against the stored table (a lookup) for the headline numbers; a 20-bundle subset is re-run live and uncached to confirm that counted calls equal executed calls and to measure label noise.
- Wall-clock is reported secondarily. Logical operations are never reported as savings.

## 6. Pre-registered hypotheses and decision rules (Phase 1 gate)
- **H1 (dependence hurts single-culprit methods).** exact(LOO-restore) at D0 minus at D2 >= 0.30, with the lower 95% bound > 0.
- **H2 (not LOO-specific).** At D2, at least one of {Shapley-B10, LLM-judge} also has exact < 0.50. If a non-oracle baseline reaches exact >= 0.90 at D2, the problem is easy and the paper is reframed.
- **H3 (efficiency headroom).** Brute force over fault units must cost >= 16 calls for at least one tier (|F| >= 4), otherwise the call-saving claim of Contribution 3 has no room (see section 7).
- **Phase 1 GO** = H1 and H2 hold, every scored tier cell has >= 20 bundles, label stability >= 0.85 on >= 40 bundles. H3 failing does not block baselines; it blocks the efficiency claim until the benchmark has a larger-|F| tier.

## 7. Known limitations and decisions needed before the full run
1. **Supply.** The pilot already consumed all 482 closed-book-wrong queries (66 kept; 106 clean-pipeline-wrong, 239 gold-type-unknown, 47 stopped only by the gold cap). A "400-query" full scale is impossible; expect about 110. The lever is `gold_type_unknown` (needs 2 verbatim mentions).
2. **Efficiency headroom.** With |F| <= 3, brute force costs <= 8 calls, so a smarter search can save at most a few calls. A stress tier D3 with 4-6 fault units (copies of the claim placed two per slice, within the existing cap of 6) is needed for a meaningful measurement.
3. **Oracle semantics.** Phase 1 scores diagnosis with oracle corrections. Claims about deployable repair wait for Phase 3.
4. **Content redundancy only.** Copies are NLI-validated paraphrases; no source/provenance dependence is established or claimed.
5. **Same model for pipeline and judge** (qwen2.5:7b); a stronger judge from the cloud is an optional robustness run.
