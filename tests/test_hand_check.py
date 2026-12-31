import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
pytest.importorskip("openpyxl")
import hand_check as H  # noqa: E402


def answers():
    return {k: {f"q{i}": (f"question {i}", "Paris", "=Paris" if i == 0 else "Paris" if i < cut else "It is Paris.", float(i < cut)) for i in range(400)} for k, cut in (("plain", 160), ("agent", 240))}


def test_sample_has_the_planned_groups_and_no_question_twice():
    A = answers()
    rows = H.draw(A)
    n = {(k, r): sum(kk == k and A[k][q][3] == r for kk, q in rows) for k in H.KINDS for r in (0.0, 1.0)}
    assert n == {(k, r): H.RIGHT if r else H.WRONG for k in H.KINDS for r in (0.0, 1.0)}
    assert len({q for _, q in rows}) == 100 and rows == H.draw(A)


def test_marks_equal_to_exact_match_give_back_the_em_difference_and_all_correct_gives_none():
    A = answers()
    rows = H.draw(A)
    same = H.score(A, rows, ["correct" if A[k][q][3] else "wrong" for k, q in rows])
    assert "40.0 -> 40.0 | 60.0 -> 60.0" in same[6] and "+20.0" in same[6] and any("REAL GAIN**" in x and "NO REAL" not in x for x in same)
    every = H.score(A, rows, ["correct"] * 100)
    assert "40.0 -> 100.0 | 60.0 -> 100.0" in every[6] and any("NO REAL GAIN SHOWN" in x for x in every)


def test_sheet_hides_prompt_and_score_and_is_never_overwritten(tmp_path, monkeypatch):
    from openpyxl import load_workbook
    A = answers()
    rows = H.draw(A)
    monkeypatch.setattr(H, "SHEET", tmp_path / "x.xlsx")
    H.write(A, rows)
    s = load_workbook(tmp_path / "x.xlsx")["Answers"]
    assert tuple(c.value for c in s[1]) == H.HEAD and s.max_row == 101
    assert [r[1] for r in s.iter_rows(min_row=2, values_only=True)] == [A[k][q][0] for k, q in rows]
    monkeypatch.setattr(H, "answers", lambda: A)
    monkeypatch.setattr(sys, "argv", ["x"])
    with pytest.raises(SystemExit, match="exists already"):
        H.main()
