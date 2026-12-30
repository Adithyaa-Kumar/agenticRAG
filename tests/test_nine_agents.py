import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import nine_agents as N  # noqa: E402


def test_one_configuration_above_the_bar_is_enough_to_fail():
    assert N.verdict({"a": 1.9, "b": -3.0}) == ("SUPPORTED", [])
    assert N.verdict({"a": 2.0, "b": -3.0}) == ("NOT SUPPORTED", ["a"])


def test_frame_ignores_question_and_evidence():
    p = "Rules.\nQuestion: {}\n\nEvidence:\n[1] title='{}' score=1.0\ntext\n\nMemory (if any):\nNone\nJSON"
    assert N.frame(p.format("who?", "A")) == N.frame(p.format("where?\nnow", "B"))
