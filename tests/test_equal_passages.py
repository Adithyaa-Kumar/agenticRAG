import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import equal_passages as T  # noqa: E402
import pair_repair as P  # noqa: E402


def test_pieces_overlap_by_twenty_words_and_stop_at_the_end():
    w = [str(i) for i in range(181)]
    got = [x.split() for x in T.cut(" ".join(w))]
    assert [(x[0], x[-1]) for x in got] == [("0", "99"), ("80", "179"), ("160", "180")]
    assert T.cut(" ".join(w[:100])) == [" ".join(w[:100])] and T.cut("") == []


def test_held_keeps_order_and_drops_repeats():
    row = {"docs_retrieved_per_hop": [["a", "b"], ["b", "c", "a"]]}
    assert T.held(row, {"a": 5, "b": 1, "c": 9}) == [5, 1, 9]


def test_repair_exchanges_and_never_grows():
    C = P.Corpus([("Red Film", "Red Film is a drama directed by Jane Roe."), ("Jane Roe", "Jane Roe is a director born in Oslo."), ("Blue Lake", "Blue Lake is a lake."), ("Green Hill", "Green Hill is a hill.")])
    S = T.repair(C, "Where was the director of Red Film born?", [2, 0, 3])
    assert S == [2, 0, 1]                                                  # the partner stays, the last other passage leaves


def test_verdict_words():
    assert T.gain_word((0.0, -2.0, 1.9)) == "EXPLAINED BY THE NUMBER OF PASSAGES"
    assert T.gain_word((3.0, 0.5, 5.0)) == "REAL GAIN" and T.gain_word((1.0, 0.1, 1.9)) == "REAL BUT SMALL" and T.gain_word((1.0, -1.0, 3.0)) == "UNDECIDED"
    assert T.side((1, 0.1, 2)) == "BETTER" and T.side((-1, -2, -0.1)) == "WORSE" and T.side((0, -1, 1)) == "NO DIFFERENCE SHOWN"


def test_model_calls_from_their_code():
    yes, no = {"hop_necessity_classification": "YES", "num_hops": 3}, {"hop_necessity_classification": "NO", "num_hops": 1}
    assert [T.calls("main_system", yes), T.calls("main_system", no), T.calls("ablation_1", yes), T.calls("baseline_b", yes), T.calls("baseline_a", yes)] == [6, 2, 5, 2, 1]


def test_prompt_is_theirs():
    assert T.PROMPT.count("{") == 2 and T.PROMPT.endswith("\n\nShort answer:") and T.PROMPT.format(question="q", context="{x}").count("{x}") == 1
