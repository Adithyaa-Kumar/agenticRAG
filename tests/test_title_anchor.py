import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import title_anchor_compare as T  # noqa: E402

TITLES = ["Film X", "Jane Roe (director)", "Other", "Empty"]
DOCS = [["film x", "jane roe"], ["jane roe", "oslo"], ["jane roe"], []]


def test_a_row_of_the_transition_matrix_sums_to_one():
    w = T.Walk(TITLES, DOCS)
    assert np.allclose(np.bincount(w.d, w.down, minlength=4) + w.alone, 1) and np.allclose(np.bincount(w.e, w.up), 1)


def test_the_walk_follows_the_title_anchor():
    """from Film X to the page titled Jane Roe, not to the page that only mentions her; brackets in the title are ignored"""
    assert T.Walk(TITLES, DOCS).rank(np.array([0.9, 0.1, 0.1, 0.1]), ["film x"], 2) == [0, 1]


def test_mass_is_kept():
    w, dense = T.Walk(TITLES, DOCS), np.zeros((7, 7))
    for d, e, a, b in zip(w.d, w.e, w.down, w.up):
        dense[d, 4 + e], dense[4 + e, d] = a, b
    dense[3, 3] = 1
    assert np.allclose(dense.sum(1), 1)
