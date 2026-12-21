# NEXT_ACTION (exactly one)
Build the Phase 1 baselines on the existing bundles and enumeration outcomes (no new model calls needed for leave-one-out): leave-one-out, sampled Shapley, LLM-judge, frozen-hop. Score each against the minimal-repair-set ground truth per tier (D0/D1/D2). Start with a spec for the metrics (exact-set match, set F1, singleton hit rate) before code.
