import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import reproduce_all as A  # noqa: E402


def test_row_and_compare_notice_a_changed_number_and_a_missing_report(tmp_path):
    t = "| a | b | EM |\n|---|---|---|\n| plain | agent | 57.5 (+1.0 [0.1, 2.0]) |\n"
    assert A.row(t, ("plain", "agent"))[2].split()[0] == "57.5" and A.row(t, ("agent",)) is None
    n, bad = A.compare(tmp_path, 0.05)
    assert n == len(bad) > 50                                            # nothing there: every check must fail, none may pass silently
    (tmp_path / A.P3).write_text("| plain | plain | 43.8 | 54.4 | 66.3 |\n**1. REPRODUCTION: PASS**", encoding="utf-8")
    bad = A.compare(tmp_path, 0.05)[1]
    assert any("reported 43.7, now 43.8" in b for b in bad) and not any("54.4" in b or "1. REPRODUCTION" in b for b in bad)


def test_the_second_table_of_a_report_is_read_and_not_the_first(tmp_path):
    (tmp_path / A.SB).write_text("## Complete evidence\n| plain RAG, 5 passages | 1.0 | 5.0 |\n## Answers, 1000 questions\n| evidence | EM | F1 |\n| plain RAG, 5 passages | 30.3 | 39.3 |\n", encoding="utf-8")
    want = [(A.SB + A.ANSWERS, (A.N5,), {1: 30.3, 2: 39.3})]
    assert A.compare(tmp_path, 0.05, want, []) == (2, [])
    assert len(A.compare(tmp_path, 0.05, [(A.SB, (A.N5,), {1: 30.3})], [])[1]) == 1


def test_every_later_check_fails_when_nothing_is_there(tmp_path):
    n, bad = A.compare(tmp_path, 0.05, A.LATER_CELLS, A.LATER_VERDICTS)
    assert n == len(bad) > 100
