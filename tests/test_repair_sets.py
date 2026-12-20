import pytest
import yaml
from itertools import combinations
from sim_world import SimLLM, make_world
from test_bundles import WORLD, ctx

from rsets.bundles import bundle_from_plan, plan_query
from rsets.repair_sets import all_states, analyze, enumerate_bundle, key_of, slice_texts


def outcomes_from(fn, F):
    return {key_of(S): {"correct": fn(S), "answer": "x"} for S in all_states(F)}


def test_states_and_cap():
    assert len(all_states(["a", "b", "c"])) == 8 and all_states([]) == [frozenset()]
    with pytest.raises(ValueError):
        all_states(list("abcdefg"))


def test_majority_world_gives_multiple_minimal_sets():
    F = ["a", "b", "c"]
    r = analyze(outcomes_from(lambda S: len(S) >= 2, F), F)
    assert r["status"] == "failed" and r["regime"] == "multiple" and r["minimal_sets"] == [["a", "b"], ["a", "c"], ["b", "c"]]
    assert r["loo_blame"] == [] and r["loo_success"] is False and r["monotone_violation"] is False


def test_regimes_singleton_joint_and_loo():
    F = ["a", "b", "c"]
    s = analyze(outcomes_from(lambda S: "a" in S, F), F)
    assert s["regime"] == "unique_singleton" and s["minimal_sets"] == [["a"]] and s["loo_blame"] == ["a"] and s["loo_success"]
    j = analyze(outcomes_from(lambda S: len(S) == 3, F), F)
    assert j["regime"] == "unique_joint" and j["minimal_sets"] == [["a", "b", "c"]] and not j["loo_success"]
    d = analyze(outcomes_from(lambda S: bool(S), F), F)                              # any single restoration fixes it
    assert d["regime"] == "multiple" and d["loo_blame"] == ["a", "b", "c"] and not d["loo_success"]


def test_status_and_monotonicity():
    F = ["a", "b"]
    assert analyze(outcomes_from(lambda S: True, F), F)["status"] == "absorbed"
    assert analyze(outcomes_from(lambda S: False, F), F)["status"] == "base_fail"
    ok = {frozenset(): False, frozenset("a"): True, frozenset("b"): False, frozenset("ab"): True}
    assert not analyze({key_of(S): {"correct": v} for S, v in ok.items()}, F)["monotone_violation"]
    bad = dict(ok); bad[frozenset("ab")] = True; bad[frozenset("b")] = True; bad[frozenset("a")] = True
    v = {frozenset(): False, frozenset("a"): True, frozenset("b"): False, frozenset("ab"): True}
    v2 = {frozenset(): False, frozenset("a"): True, frozenset("b"): True, frozenset("ab"): True}
    assert analyze({key_of(S): {"correct": x} for S, x in v2.items()}, F)["status"] == "failed"
    nonmono = {frozenset(): False, frozenset("a"): True, frozenset("b"): False, frozenset("ab"): True}
    # a state that is correct but whose superset is wrong, while the full set must still be correct -> use three units
    F3 = ["a", "b", "c"]
    f = lambda S: S in (frozenset("a"), frozenset("abc"))
    assert analyze({key_of(S): {"correct": f(S)} for S in all_states(F3)}, F3)["monotone_violation"] is True


def test_slice_texts_respect_restoration_and_order():
    c = ctx()
    b, _ = bundle_from_plan(plan_query(WORLD[8], c)[0], "D1", c)
    all_corrupt, all_clean = slice_texts(b, frozenset()), slice_texts(b, frozenset(b["fault_units"]))
    assert [len(s) for s in all_corrupt] == [len(s) for s in all_clean] and all_corrupt != all_clean
    diff = sum(x != y for sc, sk in zip(all_corrupt, all_clean) for x, y in zip(sc, sk))
    assert diff == len(b["fault_units"])


def test_end_to_end_enumeration_on_the_sim_world():
    c = ctx()
    thr = 0.5
    res = {}
    for tier in ("D0", "D2"):
        b, _ = bundle_from_plan(plan_query(WORLD[9], c)[0], tier, c)
        out = enumerate_bundle(SimLLM(), b, c.cfg, thr)
        assert len(out) == 2 ** len(b["fault_units"])
        res[tier] = analyze(out, b["fault_units"])
    assert res["D0"]["status"] == "failed" and res["D0"]["regime"] == "unique_singleton" and res["D0"]["loo_success"]
    assert res["D2"]["status"] == "failed" and res["D2"]["regime"] == "multiple" and not res["D2"]["loo_success"] and len(res["D2"]["minimal_sets"]) == 3
