from rsets.llm import Gen
from rsets.pipeline import PipelineCfg, arbiter_messages, assign_slices, distractor_pool, is_none, load_cfg, one_line, run_pipeline, specialist_messages

QUERIES = [{"query": f"q{i}", "evidence_list": [{"fact": f"fact {i} about topic {j}"} for j in range(3)]} for i in range(40)]
POOL = distractor_pool(QUERIES)
CFG = PipelineCfg()


def test_pool_is_unique_and_normalised():
    assert len(POOL) == 120 and all(n == n.lower() for _, n in POOL)
    assert len(distractor_pool(QUERIES + QUERIES)) == 120


def test_assign_round_robin_distractors_and_determinism():
    gold = ["gold a", "gold b", "gold c", "gold d"]
    s1 = assign_slices("q1", gold, "Nobody", POOL, CFG)
    s2 = assign_slices("q1", gold, "Nobody", POOL, CFG)
    assert s1 == s2                                                     # deterministic
    assert [sum(u.role == "gold" for u in s) for s in s1] == [2, 1, 1]  # round-robin
    assert all(sum(u.role == "distractor" for u in s) == 2 for s in s1)
    assert len({u.uid for s in s1 for u in s}) == 4 + 6                 # unique ids
    assert assign_slices("q2", gold, "Nobody", POOL, CFG) != s1         # varies by query


def test_distractors_never_leak_gold_answer_or_own_facts():
    gold = ["fact 7 about topic 0"]
    for s in assign_slices("q", gold, "topic 1", POOL, CFG):
        for u in s:
            if u.role == "distractor":
                assert "topic 1" not in u.text.lower() and u.text not in gold


def test_messages_and_helpers():
    m = specialist_messages("Who?", ["a", "b"])
    assert "- a\n- b" in m[1]["content"] and m[0]["role"] == "system"
    assert "1. f1\n2. f2" in arbiter_messages("Who?", ["f1", "f2"])[1]["content"]
    assert one_line("  a \n b ") == "a b" and one_line("") == "NONE"
    assert is_none("NONE") and is_none("none.") and not is_none("Nonetheless x")  # startswith NONE only for the token


class FakeLLM:
    model = "fake"

    def __init__(self):
        self.calls = []

    def chat(self, messages, max_tokens=256, **opt):
        self.calls.append((messages, max_tokens))
        user = messages[1]["content"]
        if "Evidence:" in user:                         # specialist: echo first evidence line or NONE
            lines = [l[2:] for l in user.splitlines() if l.startswith("- ")]
            return Gen(text=lines[0] if lines and "gold" in lines[0] else "NONE")
        return Gen(text="Answer: " + str(user.count("gold")) + ".")   # arbiter: counts gold findings


def test_run_pipeline_flow_and_caps():
    llm = FakeLLM()
    res = run_pipeline(llm, "Who?", [["gold x", "d"], ["d1", "d2"], ["gold y"]], CFG)
    assert res.findings == ("gold x", "NONE", "gold y") and res.answer == "2"
    assert [c[1] for c in llm.calls] == [60, 60, 60, 16] and len(llm.calls) == 4


def test_cfg_loader_ignores_gate_key(tmp_path):
    p = tmp_path / "p.yaml"; p.write_text("n_specialists: 3\nseed: 5\ngate_pipeline_clean_accuracy_min: 0.7\n")
    cfg, raw = load_cfg(p)
    assert cfg.seed == 5 and raw["gate_pipeline_clean_accuracy_min"] == 0.7
    assert load_cfg("configs/pipeline.yaml")[0] == PipelineCfg()    # shipped yaml matches dataclass defaults
