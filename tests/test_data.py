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


def test_norm_folds_accents_and_query_id_is_stable():
    from rsets.data import query_id
    assert norm("Gisele B\u00fcndchen") == "gisele bundchen" and norm("Beyonc\u00e9") == "beyonce"
    q = {"query": "Who?"}
    assert query_id(q) == query_id({"query": "Who?"}) and len(query_id(q)) == 10 and query_id(q) != query_id({"query": "Whom?"})
