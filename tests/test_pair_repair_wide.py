import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
pytest.importorskip("snowballstemmer")
import pair_repair as P  # noqa: E402
import pair_repair_wide as W  # noqa: E402


def test_verdict_and_aliases():
    assert W.verdict((2.0, 0.1, 4.0)) == "PASS" and W.verdict((1.9, 0.5, 3.0)) == "FAIL" and W.verdict((3.0, -0.1, 6.0)) == "FAIL"
    assert W.best(W.R.em, "NYC", ["New York City", "NYC"]) == 1.0


def test_baseline_stays_inside_the_search_results_and_uses_links():
    docs = [(f"Filler number {i}", f"Some text about topic{i}.") for i in range(30)]
    docs[0] = ("Silver Harbor", "Silver Harbor is a drama directed by Maria Kovacs.")
    docs[29] = ("Maria Kovacs", "Maria Kovacs was born in Szeged.")
    C = P.Corpus(docs + [("Outside", "Silver Harbor director born drama Maria Kovacs.")])
    S = W.joint(C, "Where was the director of the drama Silver Harbor born?", list(range(30)))
    assert len(S) == len(set(S)) == 10 and max(S) < 30 and {0, 29} <= set(S)


def test_arms_keep_ten_passages_and_ceiling_never_drops_gold():
    C = P.Corpus([(f"Title word{i}", f"text{i}") for i in range(40)])
    x = {"q": "text1 text2", "gold": {8, 9, 35, 36}}
    pool = list(range(30))
    assert W.build_arm("next", C, x, pool) == [*range(9), 10]
    top = W.build_arm("ceiling", C, x, pool)
    assert len(top) == 10 and x["gold"] <= set(top)
