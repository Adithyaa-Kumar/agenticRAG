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
