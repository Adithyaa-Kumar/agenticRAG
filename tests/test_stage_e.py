import json
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from rsets.noise import table as outcome_table
from rsets.repair_sets import analyze, key_of
from rsets.search import levelwise
from rsets.stage_e import ProbeOracle, border_lower_bound, boot_ci, curve, family_at, gcjr, key_index, key_read, key_reverse, levelwise_ord, mono_adaptive
import stage_e_offline as E


def make_row(qid, good_sets, k=3, read=(10, 100, 101)):
    """good_sets: restored-copy index sets (as tuples) that repair; the closure under supersets is added (monotone)."""
    units = [f"{qid}:c{j}" for j in range(k)]
    outcomes = {}
    for r in range(k + 1):
        for S in combinations(range(k), r):
            ok = any(set(g) <= set(S) for g in good_sets)
            outcomes[key_of(units[j] for j in S)] = {"answer": "x", "correct": ok, "findings": [], "read": list(read) if not S else list(read)}
    return {"bundle_id": f"{qid}:R{k}", "qid": qid, "tier": f"k{k}", "fault_units": units, "gold": "g", "outcomes": outcomes, **analyze(outcomes, units)}


def oracle_for(row):
    F = sorted(row["fault_units"])
    return F, ProbeOracle(F, outcome_table(row["outcomes"]))


def test_levelwise_matches_reference_and_order_free():
    row = make_row("q", [(0,), (1, 2)])
    F, o = oracle_for(row)
    ref = levelwise(F, ProbeOracle(F, outcome_table(row["outcomes"])))
    truth = frozenset(frozenset(s) for s in row["minimal_sets"])
    probes = []
    for key in (key_index, key_reverse, key_read({"q:c2"})):
        o = ProbeOracle(F, outcome_table(row["outcomes"]))
        assert levelwise_ord(F, o, key) == truth == ref
        probes.append(o.calls)
    assert len(set(probes)) == 1


def test_free_states_not_counted_and_curve():
    row = make_row("q", [(0, 1)])                      # joint pair only
    F, o = oracle_for(row)
    levelwise_ord(F, o, key_index)
    assert frozenset() not in o.log and frozenset(F) not in o.log
    truth = frozenset(frozenset(s) for s in row["minimal_sets"])
    c = curve(o, truth, 6)
    assert len(c) == 5 and c[-1] == 1 and c[0] == 0    # b=1 only singleton probed -> family still {full}
    assert family_at(o, 0) == frozenset([frozenset(F)])


def test_gcjr_cannot_return_size3_but_slice_domain_misses_unread():
    row = make_row("q", [(0, 1, 2)])                   # only the triple repairs
    F, o = oracle_for(row)
    assert gcjr(F, o) == frozenset()
    row2 = make_row("q", [(2,)])                       # copy 2 repairs but the slice domain is {c0,c1}
    F, o2 = oracle_for(row2)
    assert gcjr(F, o2, domain=["q:c0", "q:c1"]) == frozenset()
    F, o3 = oracle_for(row2)
    assert gcjr(F, o3) == frozenset([frozenset(["q:c2"])])


def test_mono_adaptive_exact_on_monotone_and_saves_probes():
    for goods in ([(0,)], [(0, 1)], [(0, 1, 2)], [(0,), (1, 2)]):
        row = make_row("q", goods)
        F, o = oracle_for(row)
        truth = frozenset(frozenset(s) for s in row["minimal_sets"])
        assert mono_adaptive(F, o, key_index) == truth
        assert o.calls <= 6
        B = border_lower_bound(F, outcome_table(row["outcomes"]))
        assert B is not None and B <= o.calls


def test_border_none_when_not_monotone():
    row = make_row("q", [(0,)])
    row["outcomes"][key_of(["q:c0", "q:c1"])]["correct"] = False      # superset fails
    F = sorted(row["fault_units"])
    assert border_lower_bound(F, outcome_table(row["outcomes"])) is None


def test_boot_ci_and_end_to_end(tmp_path):
    m, lo, hi = boot_ci([1, 1, 0, 1], n_boot=500)
    assert lo <= m <= hi
    recs = []
    for i, goods in enumerate([[(0,)], [(0, 1)], [(2,)], [(0,), (1, 2)]] * 3):
        rows = {}
        for k in (2, 3):
            rows[str(k)] = make_row(f"q{i}", [g for g in goods if max(g) < k] or [tuple(range(k))], k=k)
        recs.append({"qid": f"q{i}", "swap": "s", "copy_idx": {"0": 10, "1": 100, "2": 101}, "rows": rows, "n_runs": 8})
    p = tmp_path / "d.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in recs) + "\n")
    loaded = E.load(p)
    assert loaded[0]["copy_idx"][0] == 10
    out = [E.run_bundle(r["rows"]["3"], r["copy_idx"]) for r in loaded if r["rows"]["3"]["status"] == "failed"]
    assert out and all(c["gcjr_equals_loo_pairs"] and c["lv_index"]["exact"] == 1 for c in out)
