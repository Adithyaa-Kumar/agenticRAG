import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_logs as A  # noqa: E402


def test_faults_are_counted():
    r = lambda **k: json.dumps({"key": "a", "response": "x", "ptok": 100, "finish": "stop"} | k)
    got = A.audit([r(), r(response="y"), r(key="b", ptok=4096), r(key="c", finish="length", response=""), '{"key": "d', "", r(key="e", ptok=None)])
    assert {k: got[k] for k in ("rows", "lost", "two answers", "cut", "unfinished", "empty", "no count", "top")} == {"rows": 5, "lost": 1, "two answers": 1, "cut": 1, "unfinished": 1, "empty": 1, "no count": 1, "top": 4096}


def test_logs_without_answers_are_left_out():
    assert A.audit(['{"start": "wiki", "qid": "1"}']) == {}
