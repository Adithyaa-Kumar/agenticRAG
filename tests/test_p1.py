import json
import shutil
import subprocess
import sys
from itertools import combinations
from pathlib import Path

import pytest

from rsets.baselines import (Oracle, exact_shapley, judge_layout, judge_messages, loo_restore, parse_judge, predict_all,
                             random_single, shapley_sampled, table_from_outcomes)
from rsets.p1_metrics import boot_ci, paired_diff, score
from rsets.repair_sets import all_states, analyze, key_of

ROOT = Path(__file__).resolve().parents[1]


def mk(F, fn):
    return {key_of(S): {"correct": bool(fn(S)), "answer": "x", "findings": []} for S in all_states(F)}


def bundle(F, fn, tier="D2", qid="q1"):
    out = mk(F, fn)
    return {"bundle_id": f"{qid}:{tier}", "qid": qid, "tier": tier, "gold": "G", "fault_units": F, "outcomes": out, **analyze(out, F)}


F3 = ["a", "b", "c"]
MAJ = lambda S: len(S) >= 2          # three alternative minimal sets, no singleton repairs
ANY = lambda S: len(S) >= 1          # three singleton minimal sets
ONE = lambda S: "a" in S


def test_oracle_counts_distinct_states_and_reduces_to_fault_units():
    o = Oracle(F3, table_from_outcomes(mk(F3, MAJ)))
    o.ok({"a"}); o.ok({"a", "clean_unit"}); o.ok({"b"})
    assert o.calls == 2


def test_loo_is_empty_when_repair_needs_two_units_and_exact_when_singleton():
    b = bundle(F3, MAJ)
    t = table_from_outcomes(b["outcomes"])
    assert loo_restore(F3, Oracle(F3, t)) == frozenset()
    b1 = bundle(["a"], ONE, "D0")
    assert loo_restore(["a"], Oracle(["a"], table_from_outcomes(b1["outcomes"]))) == frozenset([frozenset(["a"])])


def test_scores_for_single_set_methods_on_multiple_minimal_sets():
    b = bundle(F3, MAJ)
    t = table_from_outcomes(b["outcomes"])
    M = frozenset(frozenset(s) for s in b["minimal_sets"])
    assert len(M) == 3 and b["regime"] == "multiple"
    ok = lambda S: t[frozenset(S)]
    phi, P = shapley_sampled(F3, Oracle(F3, t), "q1:D2", B=10, seed=0)
    s = score(P, M, F3, ok, b["regime"])
    assert s["exact"] == 0.0 and s["valid"] == 1.0 and s["min_card_hit"] == 1.0 and abs(s["recall"] - 1 / 3) < 1e-9 and s["precision"] == 1.0
    sp = score(predict_all(F3, Oracle(F3, t)), M, F3, ok, b["regime"])
    assert sp["valid"] == 1.0 and sp["min_card_hit"] == 0.0 and sp["exact"] == 0.0
    se = score(frozenset(), M, F3, ok, b["regime"])
    assert se["precision"] == 0.0 and se["valid"] == 0.0 and se["f1"] == 0.0


def test_exact_match_and_singleton_ok():
    b = bundle(F3, ANY)
    t = table_from_outcomes(b["outcomes"])
    M = frozenset(frozenset(s) for s in b["minimal_sets"])
    P = loo_restore(F3, Oracle(F3, t))
    s = score(P, M, F3, lambda S: t[frozenset(S)], b["regime"])
    assert P == M and s["exact"] == 1.0 and s["f1"] == 1.0 and s["unit_f1"] == 1.0
    b0 = bundle(["a"], ONE, "D0")
    t0 = table_from_outcomes(b0["outcomes"])
    s0 = score(loo_restore(["a"], Oracle(["a"], t0)), frozenset(frozenset(x) for x in b0["minimal_sets"]), ["a"], lambda S: t0[frozenset(S)], b0["regime"])
    assert s0["singleton_ok"] == 1.0


def test_shapley_exact_symmetry_and_sampled_converges_on_small_game():
    t = table_from_outcomes(mk(F3, MAJ))
    phi = exact_shapley(F3, t)
    assert all(abs(v - 1 / 3) < 1e-9 for v in phi.values()) and abs(sum(phi.values()) - 1.0) < 1e-9
    s, _ = shapley_sampled(F3, Oracle(F3, t), "q", B=400, seed=1)
    assert all(abs(v - 1 / 3) < 0.06 for v in s.values())


def test_random_single_is_seeded_and_valid_member():
    t = table_from_outcomes(mk(F3, MAJ))
    a = random_single(F3, Oracle(F3, t), "q:D2", 0)
    b = random_single(F3, Oracle(F3, t), "q:D2", 0)
    assert a == b and len(next(iter(a))) == 1


def test_judge_layout_hides_order_and_parse():
    units = [{"uid": f"u{i}", "slice": i % 3, "clean": f"clean {i}", "corrupt": (f"bad {i}" if i == 0 else None)} for i in range(6)]
    bd = {"bundle_id": "q:D1", "question": "Q?", "gold": "G", "units": units}
    text, idmap = judge_layout(bd)
    assert set(idmap.values()) == {u["uid"] for u in units} and "bad 0" in text and "clean 0" not in text
    tpl = {"system": "s", "user": "{question}|{answer}|{gold}|{evidence}"}
    msgs, idmap2 = judge_messages(tpl, bd, "wrong")
    assert idmap2 == idmap and msgs[1]["content"].startswith("Q?|wrong|G|")
    inv = {v: k for k, v in idmap.items()}
    assert parse_judge(f"FIX: {inv['u0']}, {inv['u3']}", idmap) == frozenset([frozenset(["u0", "u3"])])
    assert parse_judge("FIX: NONE", idmap) == frozenset() and parse_judge("rambling", idmap) == frozenset()
    assert parse_judge("FIX: U99", idmap) == frozenset()


def test_bootstrap_is_deterministic_and_covers_mean():
    vals = {f"q{i}": float(i % 2) for i in range(40)}
    a, b = boot_ci(vals, n=2000, seed=0), boot_ci(vals, n=2000, seed=0)
    assert a == b and a[1] <= a[0] <= a[2] and abs(a[0] - 0.5) < 1e-9
    d = paired_diff({"q1": 1.0, "q2": 0.0}, {"q1": 0.0, "q3": 1.0})
    assert d == {"q1": 1.0}


@pytest.fixture()
def proj(tmp_path):
    for d in ("src", "scripts", "configs"):
        shutil.copytree(ROOT / d, tmp_path / d, ignore=shutil.ignore_patterns("__pycache__"))
    (tmp_path / "results" / "tables").mkdir(parents=True)
    (tmp_path / "data" / "processed").mkdir(parents=True)
    rows, bundles = [], []
    for i in range(24):
        qid = f"q{i}"
        for tier, F, fn in (("D0", ["a"], ONE), ("D1", ["a", "b"], ANY), ("D2", F3, MAJ)):
            rows.append(bundle(F, fn, tier, qid))
            units = [{"uid": u, "slice": k, "clean": f"c{u}", "corrupt": f"x{u}"} for k, u in enumerate(F)] + [{"uid": "d", "slice": 2, "clean": "d", "corrupt": None}]
            bundles.append({"bundle_id": f"{qid}:{tier}", "question": "Q?", "gold": "G", "units": units, "fault_units": F})
    (tmp_path / "results" / "tables" / "p0_enum_sim_pilot.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (tmp_path / "data" / "processed" / "bundles_sim_pilot.jsonl").write_text("\n".join(json.dumps(b) for b in bundles) + "\n")
    (tmp_path / "results" / "tables" / "p0_retest_sim_pilot.json").write_text(json.dumps({"n": 20, "agree": 19, "n_requested": 20}))
    return tmp_path


def test_script_end_to_end_without_judge(proj):
    r = subprocess.run([sys.executable, "scripts/p1_baselines.py", "--model", "sim"], cwd=proj, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
    md = (proj / "reports" / "PHASE1_BASELINES_sim_pilot.md").read_text()
    assert "H1 LOO exact D0 - D2 = 1.00" in md and "H1" in md and "**PASS**" in md
    assert "| brute_force | 2.00 | 4.00 | 8.00 |" in md
    assert "label stability" in md and "NOT MET" in md          # n=20 < 40
    rows = [json.loads(l) for l in (proj / "results" / "tables" / "p1_baselines_sim_pilot.jsonl").read_text().splitlines()]
    loo = {(x["tier"]): x["exact"] for x in rows if x["method"] == "loo_restore"}
    assert loo["D0"] == 1.0 and loo["D1"] == 1.0 and loo["D2"] == 0.0


def test_script_blocks_without_enumeration(tmp_path):
    for d in ("src", "scripts", "configs"):
        shutil.copytree(ROOT / d, tmp_path / d, ignore=shutil.ignore_patterns("__pycache__"))
    r = subprocess.run([sys.executable, "scripts/p1_baselines.py", "--model", "sim"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 2 and "run_phase0" in r.stdout
