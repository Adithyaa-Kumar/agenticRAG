import itertools
import json
import random
import subprocess
import sys

import pytest

from rsets.baselines import Oracle
from rsets.search import cluster_ddmin_enum, ddmin_enum, ddmin_one, is_monotone, levelwise, loo_pairs

F = list("abcdef")
GROUPS = [{"a", "b"}, {"c", "d"}, {"e", "f"}]


def mk(fn, F=F):
    return {frozenset(c): bool(fn(frozenset(c))) for k in range(len(F) + 1) for c in itertools.combinations(F, k)}


def minimal(t):
    ok = [S for S, v in t.items() if v]
    return frozenset(S for S in ok if not any(T < S for T in ok))


def test_search_methods_recover_all_minimal_sets_on_random_monotone_functions():
    rng = random.Random(3)
    for _ in range(150):
        gens = [frozenset(rng.sample(F, rng.randint(1, 3))) for _ in range(rng.randint(1, 4))]
        t = mk(lambda S: any(g <= S for g in gens))
        M = minimal(t)
        assert is_monotone(t)
        for fn in (lambda o: levelwise(F, o), lambda o: ddmin_enum(F, o), lambda o: cluster_ddmin_enum(F, o, GROUPS)):
            o = Oracle(F, t)
            assert fn(o) == M and o.calls <= 64
        o = Oracle(F, t)
        assert ddmin_one(F, o, GROUPS) in M


def test_levelwise_is_exact_even_when_repair_is_not_monotone():
    t = mk(lambda S: S in ({frozenset("a")}, ) or S == frozenset("a") or S == frozenset("bc") or S == frozenset("abcd"))
    assert not is_monotone(t)
    assert levelwise(F, Oracle(F, t)) == minimal(t)


def test_or_redundancy_costs_loo_calls_and_joint_repair_is_found():
    t_or = mk(lambda S: len(S & {"a", "c", "e"}) >= 1)
    o = Oracle(F, t_or); assert cluster_ddmin_enum(F, o, GROUPS) == frozenset(frozenset([u]) for u in "ace") and o.calls < 64
    t_and = mk(lambda S: {"a", "c"} <= S)
    o = Oracle(F, t_and); assert cluster_ddmin_enum(F, o, GROUPS) == frozenset([frozenset("ac")])
    assert loo_pairs(F, Oracle(F, t_and)) == frozenset([frozenset("ac")])


def test_is_monotone_detects_violation():
    assert not is_monotone(mk(lambda S: S == frozenset("a")))


def test_p2_script_end_to_end_on_synthetic_data(tmp_path):
    import shutil
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    proj = tmp_path / "p"
    for d in ("scripts", "src", "configs"):
        shutil.copytree(root / d, proj / d)
    (proj / "results" / "tables").mkdir(parents=True); (proj / "data" / "processed").mkdir(parents=True); (proj / "reports").mkdir()
    Fu = ["q:g0", "q:c1", "q:c2"]
    t = mk(lambda S: len(S) >= 1, Fu)
    outcomes = {"|".join(sorted(S)): {"correct": v, "answer": "x"} for S, v in t.items()}
    t0 = {k: v for k, v in outcomes.items()}; t0[""]["correct"] = False
    row = {"bundle_id": "q:D2", "qid": "q", "tier": "D2", "gold": "g", "fault_units": Fu, "status": "failed", "regime": "multiple",
           "minimal_sets": [[u] for u in Fu], "outcomes": t0}
    bundle = {"bundle_id": "q:D2", "units": [{"uid": u, "slice": i} for i, u in enumerate(Fu)]}
    slug = "qwen2.5_7b"
    (proj / "results" / "tables" / f"p0_enum_{slug}_stress.jsonl").write_text(json.dumps(row) + "\n")
    (proj / "data" / "processed" / f"bundles_{slug}_stress.jsonl").write_text(json.dumps(bundle) + "\n")
    r = subprocess.run([sys.executable, str(proj / "scripts" / "p2_search.py"), "--model", "primary", "--scale", "stress"], capture_output=True, text=True, cwd=proj)
    assert r.returncode == 0, r.stderr[-800:]
    assert "cluster_ddmin_enum" in r.stdout and "Pre-registered checks" in r.stdout


def test_noise_audit_separates_reproducible_violations_from_noise():
    from rsets.noise import audit
    keys = {"": frozenset(), "a": frozenset("a"), "b": frozenset("b"), "a|b": frozenset("ab")}
    def mkout(vals): return {k: {"correct": vals[k]} for k in keys}
    first = mkout({"": False, "a": True, "b": False, "a|b": False})            # violation (a, ab)
    same = mkout({"": False, "a": True, "b": False, "a|b": False})
    healed = mkout({"": False, "a": True, "b": False, "a|b": True})
    r = audit(first, [same, healed])
    assert r["n_violations_first"] == 1 and r["violation_reproduced"] == [1.0, 0.0]
    assert r["still_nonmonotone"] == [True, False] and r["same_minimal_sets"] == [True, True]
    assert r["state_flip_rate"] == [0.0, 0.25]


def test_mechanism_flags_breaking_additions_and_answer_kinds():
    from rsets.mechanism import analyze_bundle, answer_kind
    Fu = ["q:g0", "q:c1"]
    outs = {"": ("Beta Corp", False), "q:g0": ("Alpha Corp", True), "q:c1": ("Beta Corp", False), "q:c1|q:g0": ("Gamma Inc", False)}
    row = {"fault_units": Fu, "outcomes": {k: {"answer": a, "correct": c} for k, (a, c) in outs.items()}}
    bundle = {"gold": "Alpha Corp", "swap": {"entity": "Beta Corp"}, "target_uid": "q:g0",
              "units": [{"uid": "q:g0", "slice": 0}, {"uid": "q:c1", "slice": 1}]}
    r = analyze_bundle(row, bundle)
    assert answer_kind("Gamma Inc", "Alpha Corp", "Beta Corp") == "other"
    assert r["fail_kind_violation"] == {"other": 1}                           # {c1,g0} fails although {g0} repairs
    assert sum(r["step_break"].values()) == 1 and sum(r["step_total"].values()) == 1


def test_aggregation_rules_predict_expected_families():
    from rsets.aggregation import make_rules, minimal_family, predicted_table
    F = ["a0", "a1", "b2", "c3"]
    bundle = {"target_uid": "a0", "units": [{"uid": "a0", "slice": 0}, {"uid": "a1", "slice": 0}, {"uid": "b2", "slice": 1}, {"uid": "c3", "slice": 2}]}
    R = make_rules(F, bundle)
    fam = lambda n: minimal_family(predicted_table(R[n], F))
    assert fam("any_restored") == frozenset(frozenset([u]) for u in F)
    assert fam("all_restored") == frozenset([frozenset(F)])
    assert fam("slice_any_majority") == frozenset(frozenset(p) for p in (("a0", "b2"), ("a0", "c3"), ("a1", "b2"), ("a1", "c3"), ("b2", "c3")))
    assert fam("target_unit_restored") == frozenset([frozenset(["a0"])])
