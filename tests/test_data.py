import json

from rsets.data import contains_match, evidence_texts, load_multihoprag, norm


def test_load_and_evidence(tmp_path):
    q = [{"query": "q", "answer": "Yes", "question_type": "x", "evidence_list": [{"fact": "f1"}, {"title": "t"}]}]
    (tmp_path / "MultiHopRAG.json").write_text(json.dumps(q))
    (tmp_path / "corpus.json").write_text(json.dumps([{"body": "b"}]))
    qs, c = load_multihoprag(tmp_path)
    assert len(qs) == 1 and len(c) == 1 and evidence_texts(qs[0]) == ["f1"]


def test_matching():
    assert norm("  The  U.S.! ") == "the u s"
    assert contains_match("Answer: The Verge.", "the verge") and not contains_match("no", "yes")
    assert not contains_match("anything", "")
