import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import title_anchor_compare as T  # noqa: E402

TITLES = ["Film X", "Jane Roe (director)", "Other", "Empty"]
DOCS = [["film x", "jane roe"], ["jane roe", "oslo"], ["jane roe"], []]


def test_a_row_of_the_transition_matrix_sums_to_one():
    w = T.Walk(TITLES, DOCS)
    assert np.allclose(np.bincount(w.d, w.down, minlength=4) + w.alone, 1) and np.allclose(np.bincount(w.ue, w.up), 1)


def test_the_walk_follows_the_title_anchor():
    """from Film X to the page titled Jane Roe, not to the page that only mentions her; brackets in the title are ignored"""
    assert T.Walk(TITLES, DOCS).rank(np.array([0.9, 0.1, 0.1, 0.1]), ["film x"], 2) == [0, 1]


def test_mass_is_kept():
    w, dense = T.Walk(TITLES, DOCS), np.zeros((7, 7))
    np.add.at(dense, (w.d, 4 + w.e), w.down)
    np.add.at(dense, (4 + w.ue, w.ud), w.up)
    dense[3, 3] = 1
    assert np.allclose(dense.sum(1), 1)


def test_a_title_anchor_exists_even_where_the_name_was_not_found_in_its_own_passage():
    """their Eq. 2: (mention + 30 * [title = name]) / sum; the passage itself gets no way back to the name"""
    w = T.Walk(["Film X", "Jane Roe"], [["film x", "jane roe"], ["oslo"]])
    k = w.id["jane roe"]
    assert dict(zip(w.ud[w.ue == k].tolist(), w.up[w.ue == k].tolist())) == {0: 1 / 31, 1: 30 / 31}
    assert set(w.e[w.d == 1]) == {w.id["oslo"]}


def test_long_lists_lose_their_last_passages_and_the_repair_keeps_the_size():
    size = {1: 4000, 2: 6000, 3: 5000}
    assert T.shorten([1, 2, 3], lambda S: "x" * sum(size[i] for i in S)) == [1, 2]
    C = T.P.Corpus([("Red Film", "Red Film is a drama directed by Jane Roe."), ("Jane Roe", "Jane Roe is a director born in Oslo."), ("Blue Lake", "Blue Lake is a lake."), ("Green Hill", "Green Hill is a hill.")])
    assert T.repair(C, "Where was the director of Red Film born?", [2, 0, 3]) == [2, 0, 1]


def test_names_with_a_title_anchor_are_counted_once():
    assert T.Walk(["Film X", "Jane Roe", "Jane Roe (actress)"], [["film x", "jane roe"], ["oslo"], []]).titled == 2
