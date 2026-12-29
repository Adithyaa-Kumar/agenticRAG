import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
pytest.importorskip("snowballstemmer")
import answer_order as A  # noqa: E402
import chain_reader as G  # noqa: E402


def test_the_two_json_readers_differ_only_in_field_order():
    a, b = (A.render(r, "HEAD ", "PASSAGES", f" TAIL {G.SHAPE} END", "Q") for r in ("paper", "reason"))
    assert a.index('"answer"') < a.index('"reasoning"') and b.index('"answer"') > b.index('"reasoning"') and sorted(a.replace(",", "").split()) == sorted(b.replace(",", "").split())


def test_the_two_text_readers_share_everything_but_the_last_instruction():
    a, b = (A.render(r, "H", "PASSAGES", "T", "Q") for r in ("direct", "think"))
    assert a.split("PASSAGES")[0] == b.split("PASSAGES")[0] and "PASSAGES" in b


def test_parsing():
    assert A.parse("direct", " Paris\n") == "Paris" and A.parse("direct", "Answer: Paris.\nBecause") == "Paris."
    assert A.parse("think", "The answer: maybe X.\nSo.\n**Answer:** *Paris*") == "Paris" and A.parse("think", "Only reasoning, cut off") == ""
    assert A.parse("paper", '{"answer": "Paris"}') == "Paris"


def test_later_claims_count_only_after_the_earlier_ones():
    assert A.gate((12, 1, 20), (4, 1, 7), (3, 1, 5)) == ["PASS", "PASS", "PASS"]
    assert A.gate((9, 1, 20), (4, 1, 7), (3, 1, 5)) == ["FAIL", "NOT TESTED", "NOT TESTED"]
    assert A.gate((12, 1, 20), (4, -1, 7), (3, 1, 5)) == ["PASS", "FAIL", "NOT TESTED"]


def test_offered_separates_comparisons_from_chains():
    assert A.offered({"q": "Which film came out first, Blind Shaft or The Mask Of Fu Manchu?", "answers": ["The Mask of Fu Manchu"]})
    assert A.offered({"q": "Are both people Danish?", "answers": ["no"]})
    assert not A.offered({"q": "Who is the mother of the director of film Polish-Russian War?", "answers": ["Malgorzata Braunek"]})
