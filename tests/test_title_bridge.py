import gzip
import json
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
pytest.importorskip("snowballstemmer")
import pair_repair_wiki as V  # noqa: E402
import title_bridge as B  # noqa: E402


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """300 random passages with different titles, once in memory and once on disk"""
    rng, d = random.Random(1), tmp_path_factory.mktemp("bridge")
    names = [f"{a} {b}" for a in "Alder Birch Cedar Dogwood Elder Ferns Gorse Hazel Ivory Junip".split() for b in "Bridge Castle River Story Runs".split()] + ["Oak", "The", "Running", "The Running (film)", "Émile Zola", "AT&amp;T"]
    ps = [(t, " ".join(rng.choice([*names, "won", "the", "prize", "in", "city", "born", "film"]) for _ in range(rng.randint(5, 25)))) for t in names]
    qs = [" ".join(rng.sample(names, 2)) + " prize city" for _ in range(80)]
    with gzip.open(d / "c.gz", "wt", encoding="utf-8") as f:
        f.writelines(json.dumps({"title": t, "text": x}) + "\n" for t, x in ps)
    V.build(d / "c.gz", d / "w.sqlite", qs, len(ps))
    W = V.Wiki(d / "w.sqlite")
    B.build_titles(W, d / "t.sqlite", qs)
    return B.Memory([t for t, _ in ps], [x for _, x in ps]), B.Disk(W, d / "t.sqlite"), qs, len(ps)


def test_disk_and_memory_choose_the_same_passages(world):
    M, D, qs, n = world
    rng, moved = random.Random(2), 0
    for q in qs:
        v = [rng.random() for _ in range(n)]
        score = lambda x: {i: v[i] for i in x}
        ranked = sorted(rng.sample(range(n), 30), key=lambda i: -v[i])
        k = rng.randint(3, 12)
        a = B.bridge(M, q, ranked, score, k)
        assert a == B.bridge(D, q, ranked, score, k)
        assert len(a) == len(set(a)) == k and a[:min(3, k - 2)] == ranked[:min(3, k - 2)]
        moved += a != ranked[:k]
    assert moved > 40


def test_a_page_named_by_a_seed_takes_a_last_place_and_question_names_are_ignored():
    M = B.Memory(["Northport", "Harbor Museum", "Quiet Lake"] + [f"Page {i}" for i in range(80)], ["The town opened Harbor Museum near Quiet Lake", "Mira Chen designed the building", "A lake"] + ["Local history"] * 80)
    v = {i: 1 - i / 100 for i in range(83)} | {1: -1.0, 2: -1.0}
    score, ranked = lambda x: {i: v[i] for i in x}, [0, *range(3, 83)]
    assert B.bridge(M, "Who designed the museum in Northport ?", ranked, score, 10)[-2:] == [1, 2]
    assert B.bridge(M, "Who designed Harbor Museum in Northport ?", ranked, score, 10)[-1:] == [2] and 1 not in B.bridge(M, "Who designed Harbor Museum in Northport ?", ranked, score, 10)


def test_the_start_holds_one_passage_per_page():
    M = B.Memory(["A one", "A one", "B two"], ["x", "y", "z"])
    assert B.order(M, [0, 1, 2], lambda x: {i: {0: 1.0, 1: 2.0, 2: 0.5}[i] for i in x}) == [1, 2]
