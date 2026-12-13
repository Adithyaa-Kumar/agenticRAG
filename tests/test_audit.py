from rsets.audit import build_index, components, match_evidence, similarity, summarize

A = "The central bank raised interest rates by half a point on Tuesday citing persistent inflation in housing and services."
CORPUS = [
    {"title": "Bank raises rates", "url": "http://x/1", "source": "S1", "body": A},
    {"title": "Central bank hikes rates", "url": "http://y/2", "source": "S2", "body": A + " Analysts expected the move."},
    {"title": "Volcano erupts", "url": "http://z/3", "source": "S3", "body": "A volcano in Iceland erupted overnight sending ash across the north atlantic and closing flights."},
]
QUERIES = [
    {"query": "q1", "question_type": "inference_query", "evidence_list": [{"url": "http://x/1", "source": "S1", "fact": "f"}, {"title": "Volcano erupts", "source": "S3", "fact": "g"}]},
    {"query": "q2", "question_type": "null_query", "evidence_list": []},
    {"query": "q3", "question_type": "comparison_query", "evidence_list": [{"title": "  volcano   ERUPTS ", "source": "S3", "fact": "h"}]},
]


def test_matching_by_url_then_title():
    idx = build_index(CORPUS)
    assert match_evidence({"url": "http://y/2"}, idx) == 1
    assert match_evidence({"title": " volcano  erupts"}, idx) == 2
    assert match_evidence({"title": "nope"}, idx) is None


def test_components_group_near_duplicates_only():
    lab = components(similarity(CORPUS), 0.8)
    assert lab[0] == lab[1] != lab[2]


def test_summarize():
    s = summarize(QUERIES, CORPUS, thresholds=(0.8,))
    assert s["evidence_match_rate"] == 1.0 and s["evidence_per_query"] == {0: 1, 1: 1, 2: 1}
    r = s["by_threshold"]["0.8"]
    assert r["clusters"] == 2 and r["docs_in_multi_doc_clusters"] == 2 and r["largest_cluster"] == 2
    assert r["queries_with_evidence"] == 2                       # null query excluded
    assert r["frac_queries_any_evidence_doc_redundant"] == 0.5    # only q1 has a redundant evidence doc
    assert r["frac_queries_all_evidence_docs_redundant"] == 0.0
