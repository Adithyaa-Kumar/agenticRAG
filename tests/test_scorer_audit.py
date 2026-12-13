import pytest

from rsets.scorer_audit import make_sheet, score, wilson


def rows(n=200):
    return [{"qid": f"q{i}", "question": f"Q{i}", "gold": "G", "pred_evidence": f"pe{i}", "pred_closed": f"pc{i}",
             "correct_evidence": i % 10 != 0, "correct_closed": i % 3 == 0} for i in range(n)]


def test_wilson_basic():
    lo, hi = wilson(0, 50)
    assert lo == 0.0 and 0.05 < hi < 0.09          # "rule of three"-like upper bound for 0/50
    assert wilson(0, 0) == (0.0, 1.0) and wilson(10, 10)[1] == 1.0


def test_sheet_is_blind_stratified_and_deterministic():
    sheet, key = make_sheet(rows(), n_per_cell=20, seed=0)
    assert len(sheet) == 80 and set(sheet[0]) == {"row_id", "question", "gold", "pred", "human_correct"}   # no auto label in the sheet
    assert (sheet, key) == make_sheet(rows(), n_per_cell=20, seed=0)
    cells = {(k["mode"], k["auto"]) for k in key}
    assert cells == {("evidence", 1), ("evidence", 0), ("closed", 1), ("closed", 0)}
    assert all(sum(1 for k in key if (k["mode"], k["auto"]) == c) == 20 for c in cells)


def test_score_counts_errors_and_rejects_blanks():
    sheet, key = make_sheet(rows(), n_per_cell=5, seed=1)
    with pytest.raises(ValueError):
        score(sheet, key)
    k = {r["row_id"]: r for r in key}
    for r in sheet:
        r["human_correct"] = str(k[r["row_id"]]["auto"])          # human agrees everywhere ...
    sheet[0]["human_correct"] = str(1 - int(k[sheet[0]["row_id"]]["auto"]))   # ... except one
    rep = score(sheet, key)
    assert rep["n"] == 20 and len(rep["disagreements"]) == 1
    assert rep["false_positive"]["errors"] + rep["false_negative"]["errors"] == 1
