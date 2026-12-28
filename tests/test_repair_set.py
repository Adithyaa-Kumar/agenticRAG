import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
pytest.importorskip("snowballstemmer")
import pair_repair as P  # noqa: E402
import repair_set as Z  # noqa: E402

DOCS = [("Silver Harbor", "Silver Harbor is a drama directed by Maria Kovacs."), ("Golden Valley", "Golden Valley is a comedy directed by Peter Lang."),
        ("Maria Kovacs", "Maria Kovacs was a film director who died in 1990."), ("Peter Lang", "Peter Lang was a film director who died in 1975.")] + [(f"Filler number {i}", f"Text about topic{i}.") for i in range(12)]
Q = "Which film has the director who died first, Silver Harbor or Golden Valley?"


@pytest.fixture(scope="module")
def C():
    return P.Corpus(DOCS)


def test_two_broken_chains_are_found_and_both_repaired(C):
    S = [0, 1, *range(4, 12)]
    assert {(a, j) for _, a, j in Z.diagnose(C, Q, S)} == {(0, 2), (1, 3)}
    T = Z.repair_set(C, Q, S)
    assert len(T) == 10 and {0, 1, 2, 3} <= set(T)


def test_only_the_broken_chain_is_repaired_and_a_complete_set_is_left_alone(C):
    assert [(a, j) for _, a, j in Z.diagnose(C, Q, [0, 1, 2, 4])] == [(1, 3)]
    assert Z.diagnose(C, Q, [0, 1, 2, 3]) == [] and Z.repair_set(C, Q, [0, 1, 2, 3]) == [0, 1, 2, 3]


def test_verdict():
    assert Z.verdict((5.0, 0.1, 9.0)).startswith("SURVIVES") and Z.verdict((4.9, 1.0, 9.0)) == "KILLED" and Z.verdict((7.0, -0.1, 14.0)) == "KILLED"
