import random

import pytest

from rsets.entities import (build_entity_stats, canon, choose_swap, corrupt_text, find_mentions, gold_label, stub_tagger, tokenize_spans)
from rsets.nli import entail_index, stub_entailer, to_probs


def mentions(text, gold, **kw):
    return [text[s:e] for s, e in find_mentions(text, gold, **kw)]


def test_find_mentions_uses_scorer_semantics():
    assert mentions("SBF, who was once the richest person under 30, now faces a criminal trial. Bankman-Fried pleaded not guilty.", "Sam Bankman-Fried") == ["SBF", "Bankman-Fried"]
    assert mentions("Google's search deal was criticised.", "Google") == ["Google"]
    assert mentions("The Fed raised rates; the Federal Reserve met on Tuesday.", "The Federal Reserve") == ["Fed", "Federal Reserve"]
    assert mentions("Apple unveiled a laptop.", "Google") == []
    assert mentions("Taylor Swift attended.", "Taylor Swift and Travis Kelce") == []         # conjunctive gold needs every conjunct
    assert mentions("Sam Bankman-Fried arrived with Sam Altman.", "Sam Bankman-Fried") == ["Sam Bankman-Fried"]   # a bare first name is not a mention


def test_fallback_threshold_finds_short_forms():
    assert mentions("The Warriors won on Tuesday.", "Golden State Warriors") == ["Warriors"]


def test_corrupt_text_replaces_all_mentions_and_the_article():
    t = "SBF met the Google team; Bankman-Fried left."
    out = corrupt_text(t, find_mentions(t, "Sam Bankman-Fried"), "Elon Musk")
    assert out == "Elon Musk met the Google team; Elon Musk left."
    t2 = "He joined the Google team."
    assert corrupt_text(t2, find_mentions(t2, "Google"), "Apple") == "He joined Apple team."     # article removed with the mention
    assert find_mentions(out, "Sam Bankman-Fried") == []


def test_stats_typing_and_swap_selection():
    facts = ["Alpha Corp announced a deal.", "Alpha Corp grew.", "Beta Inc fell.", "Beta Inc rose.", "Beta Inc split.", "Gamma Group won.", "Gamma Group lost.",
             "Gamma Group paused.", "Delta Corp hired.", "Delta Corp fired.", "Delta Corp paid."]
    stats = build_entity_stats(facts, stub_tagger)
    assert stats["Beta Inc"] == {"label": "ORG", "count": 3} and canon("The Beta Inc") == "Beta Inc"
    assert gold_label("Alpha Corp", stats) == "ORG" and gold_label("Unknown Corp", stats) is None
    swap = choose_swap("ORG", "Alpha Corp", stats, random.Random(0), min_count=3)
    assert swap in {"Beta Inc", "Gamma Group", "Delta Corp"} and swap != "Alpha Corp"
    assert choose_swap("PERSON", "Alpha Corp", stats, random.Random(0)) is None


def test_tokenize_trims_punctuation_and_possessives():
    t = "Google's rival, Apple Inc. announced."
    assert [t[s:e] for s, e in tokenize_spans(t)] == ["Google", "rival", "Apple", "Inc", "announced"]


def test_nli_helpers():
    assert entail_index({0: "contradiction", 1: "ENTAILMENT", 2: "neutral"}) == 1 and entail_index(None) == 1 and entail_index({0: "entailment"}) == 0
    p = to_probs([[2.0, 0.5, 0.1]]); assert abs(p.sum() - 1) < 1e-9 and p[0].argmax() == 0
    q = to_probs([[0.1, 0.8, 0.1]]); assert q[0, 1] == pytest.approx(0.8)          # already probabilities: untouched
    assert stub_entailer("a b c d", "a b c e") > 0.9 and stub_entailer("a b c d", "x y z") < 0.5


def test_real_spacy_typing_if_available():
    pytest.importorskip("spacy")
    try:
        from rsets.entities import spacy_tagger
        tag = spacy_tagger()
    except OSError:
        pytest.skip("en_core_web_sm not installed")
    stats = build_entity_stats(["Sam Bankman-Fried, former CEO of FTX, faces trial."] * 3 + ["Google released a phone."] * 3, tag)
    assert gold_label("Sam Bankman-Fried", stats) == "PERSON" and gold_label("Google", stats) == "ORG"
