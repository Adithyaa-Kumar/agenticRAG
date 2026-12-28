import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
pytest.importorskip("snowballstemmer")
import chain_reader as G  # noqa: E402
import pair_repair as P  # noqa: E402

DOCS = [("The Heart of Doreon", "The Heart of Doreon is a drama directed by Maria Kovacs."), ("El Tonto", "El Tonto is a comedy directed by Peter Lang."), ("Maria Kovacs", "Maria Kovacs was a director born in 1920."),
        ("Peter Lang", "Peter Lang was a director born in 1975."), ("Heart (1987 film)", "Heart is a film about boxing."), ("Unrelated thing", "Nothing here.")]
Q = "Which film whose director was born first, El Tonto or The Heart Of Doreon?"


@pytest.fixture(scope="module")
def C():
    return P.Corpus(DOCS)


def test_chains_pair_each_named_film_with_its_director_and_skip_part_names(C):
    assert sorted(G.chains(C, Q, [0, 1, 2, 3, 4, 5])) == [(0, 2), (1, 3)]
    assert G.chains(C, Q, [1, 5]) == [(1, None)]


def test_every_reader_but_the_papers_gives_the_answer_last(C):
    for r in ("reason", "chains"):
        s = G.shape(r, C, Q, [0, 1, 2, 3])
        assert list(json.loads(s.replace("false", "false")))[-1] == "answer"
    assert set(json.loads(G.shape("reason", C, Q, [0]))) == set(json.loads(G.SHAPE)) and list(json.loads(G.SHAPE))[0] == "answer"
    assert "Peter Lang" in G.shape("chains", C, Q, [0, 1, 2, 3])


def test_kinds_and_verdicts():
    x = {"q": Q, "answers": ["The Heart Of Doreon"]}
    assert [G.kind(a, x) for a in ("the heart of doreon", "El Tonto", "Peter Lang", "Insufficient evidence", "yes")] == ["right", "wrong choice from the question", "something the question did not offer", "no answer", "wrong yes/no"]
    assert G.verdicts((10, 1, 19), (5, 1, 9), (5, 1, 9))[:2] == ("SUPPORTED", "SURVIVES")
    assert G.verdicts((9.9, 1, 19), (30, 1, 40), (4.9, 1, 9))[:2] == ("KILLED", "KILLED") and G.verdicts((20, 5, 30), (4, 1, 9), (6, -1, 13))[:2] == ("KILLED", "KILLED")
