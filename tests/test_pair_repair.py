import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
pytest.importorskip("snowballstemmer")
import pair_repair as P  # noqa: E402

DOCS = [("Silver Harbor (film)", "Silver Harbor is a 1990 drama directed by Maria Kovacs."),
        ("Maria Kovacs", "Maria Kovacs is a director born in Szeged, Hungary."),
        ("Szeged", "Szeged is a city near the southern border."),
        ("Drama festival", "A festival about drama, film and harbor towns where directors are born and born again."),
        ("Oak", "Oak is a tree.")]
Q = "Where was the director of the drama Silver Harbor born?"


@pytest.fixture(scope="module")
def corpus():
    return P.Corpus(DOCS)


def test_links_follow_titles_without_the_bracket(corpus):
    assert corpus.out[0] == {1} and corpus.out[1] == {2} and 0 in corpus.inn[1]


def test_pair_rule_finds_the_missing_hop(corpus):
    assert P.pick("rule", corpus, Q, [0, 3]) == [(1, 0)]


def test_gap_check_leaves_complete_evidence_alone(corpus):
    assert P.pick("gap", corpus, Q, [0, 1, 3]) == [] and P.pick("rule", corpus, Q, [0, 1, 3]) != []


def test_change_is_one_passage_and_protects_the_partner():
    assert P.change([5, 6], 9) == ([5, 6, 9], None)
    S = list(range(10))
    assert P.change(S, 99, partner=3) == (S[:9] + [99], 9)
    assert P.change(S, 99, partner=9) == (S[:8] + [9, 99], 8)
    assert len(P.change(list(range(17)), 99)[0]) == 17                  # evidence larger than the budget keeps its size


def test_bm25_control_skips_passages_already_held(corpus):
    j = P.pick("bm25", corpus, Q, [0, 1])[0][0]
    assert j not in (0, 1)


def test_verdict_follows_the_fixed_rule():
    assert P.verdict((3.0, 1.0, 5.0), (0.5, -1.0, 2.0)) == "SURVIVES"
    assert P.verdict((1.9, 0.5, 3.3), (2.0, 1.0, 3.0)) == "KILLED"      # below +2.0
    assert P.verdict((2.5, -0.1, 5.1), (2.0, 1.0, 3.0)) == "KILLED"     # interval includes 0
    assert P.verdict((3.0, 1.0, 5.0), (-0.1, -2.0, 1.8)) == "KILLED"    # plain RAG gets worse
