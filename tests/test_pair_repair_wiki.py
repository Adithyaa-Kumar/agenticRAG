import gzip
import json
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
pytest.importorskip("snowballstemmer")
import pair_repair as P  # noqa: E402
import pair_repair_wiki as V  # noqa: E402


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """300 random passages that name each other, once in memory and once on disk"""
    rng, d = random.Random(1), tmp_path_factory.mktemp("wiki")
    names = [f"{a} {b}" for a in "Alder Birch Cedar Dogwood Elder Ferns Gorse Hazel Ivory Junip".split() for b in "Bridge Castle River Story Runs".split()] + ["Mapleton", "Oak", "The Running (film)", "The Running (novel)"]
    ps = [(t, " ".join(rng.choice([*names, "won", "prize", "in", "city", "born", "running", "runs", "Mapletons"]) for _ in range(rng.randint(5, 25)))) for t in names]
    qs = [" ".join(rng.sample(names, 2)) + " prize city" for _ in range(60)]
    with gzip.open(d / "c.gz", "wt", encoding="utf-8") as f:
        f.writelines(json.dumps({"_id": str(i), "title": t, "text": x, "metadata": {}}) + "\n" for i, (t, x) in enumerate(ps))
    V.build(d / "c.gz", d / "w.sqlite", qs, len(ps))
    return P.Corpus(ps), V.Wiki(d / "w.sqlite"), qs


def test_links_and_counts_are_the_same_on_disk_and_in_memory(world):
    C, W, qs = world
    for i in range(C.n):
        assert set(W.out(i)) == C.out[i] and W.set(i) == C.set[i]
        assert set(W.inn(i)) == C.inn[i] if len(C.inn[i]) <= P.HUB else len(W.inn(i)) > P.HUB
    assert all(W.idf(w) == C.idf(w) for q in qs for w in C.stems(q))


def test_the_repair_makes_the_choices_of_pair_repair(world):
    C, W, qs = world
    rng, moved = random.Random(2), 0
    for q in qs:
        S = rng.sample(range(C.n), rng.randint(2, 10))
        T = S
        for j, i in P.pick("gap", C, q, S):
            T = P.change(T, j, i)[0]
        assert V.repair(C, q, S)[0] == T == V.repair(W, q, S)[0]
        for arm in ("gap", "rule", "alone"):
            assert V.choices(C, q, S)[0][arm] == V.choices(W, q, S)[0][arm] == next(iter(P.pick(arm, C, q, S)), None)
        moved += T != S
    assert moved > 5


def test_verdict_needs_size_and_both_intervals():
    assert V.verdict((7, 5, 9), (3, 1, 5)) == "PASS"
    assert "PASS" not in (V.verdict((6.4, 5, 8), (3, 1, 5)), V.verdict((7, 5, 9), (1, -1, 3)))
