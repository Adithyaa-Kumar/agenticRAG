import pytest

from rsets.llm import Gen
from rsets.pipeline import (PipelineCfg, PoolFact, arbiter_messages, assign_slices, distractor_pool, is_none, leak_violations, leaks, load_cfg,
                            one_line, pool_fact, run_pipeline, specialist_messages, terms_of)

QUERIES = [{"query": f"q{i}", "evidence_list": [{"fact": f"fact {i} about topic {j}", "url": f"http://a/{i}"} for j in range(3)]} for i in range(40)]
POOL = distractor_pool(QUERIES)
CFG = PipelineCfg()


def test_pool_is_unique_with_articles():
    assert len(POOL) == 120 and POOL[0].article == "http://a/0" and isinstance(POOL[0], PoolFact)
    assert len(distractor_pool(QUERIES + QUERIES)) == 120


def test_terms_and_leaks_are_alias_aware():
    t = terms_of("Sam Bankman-Fried")
    assert t.initialism == "sbf" and "bankman" in t.tokens
    for text in ["SBF was in court.", "Bankman-Fried spoke.", "sam altman met him", "Sam Bankman-Fried's trial"]:
        assert leaks(pool_fact(text), t), text
    assert not leaks(pool_fact("Google announced a new phone."), t)
    assert leaks(pool_fact("The sportsbook changed its lines."), terms_of("Sportsbooks"))        # plural/singular
    assert leaks(pool_fact("The Federal Reserve raised rates"), terms_of("The Federal Reserve (Fed)"))


def test_assign_round_robin_distractors_and_determinism():
    gold = ["gold a", "gold b", "gold c", "gold d"]
    s1 = assign_slices("q1", gold, "Nobody", POOL, CFG)
    assert s1 == assign_slices("q1", gold, "Nobody", POOL, CFG)
    assert [sum(u.role == "gold" for u in s) for s in s1] == [2, 1, 1]
    assert all(sum(u.role == "distractor" for u in s) == 2 for s in s1)
    assert len({u.uid for s in s1 for u in s}) == 10
    assert assign_slices("q2", gold, "Nobody", POOL, CFG) != s1


def test_distractor_exclusions_answer_article_forbidden_and_near_duplicates():
    pool = [pool_fact(f"filler {i} word{i} other{i}", f"art{i}") for i in range(40)]
    pool += [pool_fact("SBF attended a hearing today", "x1"), pool_fact("Musk bought a platform", "x2"), pool_fact("alpha beta gamma delta epsilon zeta", "x3"),
             pool_fact("alpha beta gamma delta epsilon zeta eta", "x4"), pool_fact("unrelated sentence in the gold article", "GOLDART")]
    sl = assign_slices("q", ["alpha beta gamma delta epsilon zeta"], "Sam Bankman-Fried", pool, CFG, gold_articles=["GOLDART"], forbidden=["Elon Musk"])
    texts = {u.text for s in sl for u in s if u.role == "distractor"}
    assert not any("SBF" in t or "Musk" in t or "GOLD" in t.upper() or t.startswith("alpha") for t in texts)


def test_leak_audit_catches_violations():
    units = [{"uid": "q:d0.0", "role": "distractor", "clean": "SBF attended"}, {"uid": "q:d0.1", "role": "distractor", "clean": "fine filler text"},
             {"uid": "q:g0", "role": "gold", "clean": "Sam Bankman-Fried did x"}]
    bad = leak_violations(units, "Sam Bankman-Fried", ["Sam Bankman-Fried did x"], [], [], CFG, {})
    assert len(bad) == 1 and "q:d0.0" in bad[0]


def test_messages_and_helpers():
    assert "- a\n- b" in specialist_messages("Who?", ["a", "b"])[1]["content"]
    assert "UNKNOWN" in arbiter_messages("Who?", ["f"])[0]["content"] and "ONLY the evidence" in specialist_messages("Q", ["a"])[0]["content"].replace("only", "ONLY")
    assert one_line("  a \n b ") == "a b" and one_line("") == "NONE"
    assert is_none("NONE") and is_none("none.") and not is_none("Nonetheless x")


class FakeLLM:
    model = "fake"

    def __init__(self):
        self.calls = []

    def chat(self, messages, max_tokens=256, **opt):
        self.calls.append((messages, max_tokens))
        user = messages[1]["content"]
        if "Evidence:" in user:
            lines = [l[2:] for l in user.splitlines() if l.startswith("- ")]
            return Gen(text=lines[0] if lines and "gold" in lines[0] else "NONE")
        return Gen(text="Answer: " + str(user.count("gold")) + ".")


def test_run_pipeline_flow_and_caps():
    llm = FakeLLM()
    res = run_pipeline(llm, "Who?", [["gold x", "d"], ["d1", "d2"], ["gold y"]], CFG)
    assert res.findings == ("gold x", "NONE", "gold y") and res.answer == "2"
    assert [c[1] for c in llm.calls] == [80, 80, 80, 16]


def test_cfg_loader_ignores_gate_key(tmp_path):
    p = tmp_path / "p.yaml"; p.write_text("n_specialists: 3\nseed: 5\ngate_pipeline_clean_accuracy_min: 0.7\n")
    cfg, raw = load_cfg(p)
    assert cfg.seed == 5 and raw["gate_pipeline_clean_accuracy_min"] == 0.7
    assert load_cfg("configs/pipeline.yaml")[0] == PipelineCfg()
    with pytest.raises(ValueError):
        assign_slices("q", ["g"], "x", POOL[:3], CFG)
