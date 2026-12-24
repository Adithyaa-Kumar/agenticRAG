import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import stage_e_tau as T
from test_stage_e import make_row

CI = {0: 10, 1: 100, 2: 101}


def test_classes_and_symmetry():
    any_clean = T.classify(make_row("q", [(0,), (1,), (2,)]), CI)
    assert any_clean["cls"] == "any_clean" and any_clean["tau"] == 1 and any_clean["symmetric"] == 1 and any_clean["loo_exact"] == 1
    some = T.classify(make_row("q", [(0,), (2,)]), CI)
    assert some["cls"] == "some_singletons" and some["singletons"] == [0, 2] and some["symmetric"] == 0 and some["loo_exact"] == 1
    joint = T.classify(make_row("q", [(0, 1), (0, 2), (1, 2)]), CI)             # majority of 3
    assert joint["cls"] == "joint" and joint["tau"] == 2 and joint["symmetric"] == 1 and joint["loo_exact"] == 0
    mixed = T.classify(make_row("q", [(0,), (1, 2)]), CI)
    assert mixed["cls"] == "some_singletons" and mixed["n_min"] == 2 and mixed["loo_exact"] == 0


def test_read_tracking_and_report(tmp_path):
    c = T.classify(make_row("q", [(1,)], read=(10, 100)), CI)                    # copy 2 (para 101) unread
    assert c["read"] == [0, 1] and c["singletons"] == [1]
    recs = []
    for i, goods in enumerate([[(0,)], [(0, 1, 2)], [(1,), (2,)], [(0,), (1,), (2,)]] * 3):
        rows = {str(k): make_row(f"q{i}", [g for g in goods if max(g) < k] or [tuple(range(k))], k=k) for k in (2, 3)}
        recs.append({"qid": f"q{i}", "swap": "s", "copy_idx": {"0": 10, "1": 100, "2": 101}, "rows": rows, "n_runs": 8})
    p = tmp_path / "d.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in recs) + "\n")
    loaded = T.load(p)
    cells = {3: [T.classify(r["rows"]["3"], r["copy_idx"]) for r in loaded if r["rows"]["3"]["status"] == "failed"]}
    md = T.render(cells, "x", len(loaded))
    assert "any_clean" in md and "tau distribution" in md
