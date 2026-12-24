from rsets.bundles import PARA_SYS
from rsets.llm import Gen
from rsets.nli import stub_entailer
from rsets.redundancy import baselines, enumerate_redundant, make_mirror, summarize, support_sentence
from test_c1 import ChainLLM, make_q

OTHERS = ["Delta Lake", "Echo Hill", "Foxtrot Cup", "Golf Bay", "Hotel Row", "India Moon"]


class ParaChain(ChainLLM):
    def chat(self, messages, max_tokens=256, **opt):
        s = messages[0]["content"]
        if s.startswith(("Rewrite", "Restate", "Paraphrase", "Say the same")):
            words = ["Reportedly", "Notably", "Indeed", "Allegedly", "Clearly", "Evidently", "Apparently", "Officially", "Publicly", "Famously"]
            return Gen(text=words[PARA_SYS.index(s) % len(words)] + ", " + messages[1]["content"])
        return super().chat(messages, max_tokens, **opt)


def test_support_sentence_and_mirror_validation():
    assert support_sentence("Intro here. Beta River is named after the Gamma Prize. End.", "Gamma Prize") == "Beta River is named after the Gamma Prize."
    m, r = make_mirror(ParaChain(), "Beta River is named after the Gamma Prize.", "Gamma Prize", 1, stub_entailer)
    assert r == "valid" and "Gamma Prize" in m
    m2, r2 = make_mirror(ChainLLM(), "Beta River is named after the Gamma Prize.", "Gamma Prize", 1, stub_entailer)    # ChainLLM returns an unrelated line
    assert m2 is None


def test_enumerate_redundant_and_summary():
    recs = []
    for i in range(3):
        rec, why = enumerate_redundant(ParaChain(), make_q(i), 0, OTHERS, stub_entailer)
        assert why is None and rec["n_runs"] <= 8 and set(rec["rows"]) == {"1", "2", "3"}
        for k, row in rec["rows"].items():
            assert len(row["outcomes"]) == 2 ** int(k) and row["status"] in {"failed", "absorbed", "base_fail"}
        recs.append(rec)
    s = summarize(recs)
    assert s["n_valid_questions"] == 3 and s["decision"] in {"STAGE-D-PASS", "STAGE-D-FAIL"} and set(s["structural_floor"]) == {"all_copies", "first_copy", "last_copy", "all_singletons", "read_set"}


def test_baselines_read_set_and_floor_arithmetic():
    row = {"fault_units": ["q:c0", "q:c1", "q:c2"], "outcomes": {"": {"read": [2, 100]}}}
    b = baselines(row, {0: 2, 1: 100, 2: 101})
    assert b["read_set"] == [[0, 1]] and b["last_copy"] == [[2]] and b["all_singletons"] == [[0], [1], [2]]


def test_enumerate_generalised_hop_and_copies():
    got = 0
    for hop in (1, 2, 3):
        for i in range(4):
            rec, why = enumerate_redundant(ParaChain(), make_q(i), 0, OTHERS, stub_entailer, hop=hop, copies=4)
            if rec is None:
                continue
            got += 1
            assert rec["hop"] == hop and rec["copies"] == 4 and set(rec["rows"]) == {"1", "2", "3", "4"} and rec["n_runs"] <= 16
            assert set(rec["copy_idx"]) == {0, 1, 2, 3} and len(rec["clean_t"]) == 4
            for k, row in rec["rows"].items():
                assert len(row["outcomes"]) == 2 ** int(k)
    assert got >= 3
    import pytest
    with pytest.raises(ValueError):
        enumerate_redundant(ParaChain(), make_q(0), 0, OTHERS, stub_entailer, hop=4)


def test_make_mirror_avoids_duplicates():
    class ConstPara(ChainLLM):
        def chat(self, messages, max_tokens=256, **opt):
            return Gen(text="Reportedly, " + messages[1]["content"])

    m, r = make_mirror(ConstPara(), "Beta River is named after the Gamma Prize.", "Gamma Prize", 3, stub_entailer)
    assert r == "valid"
    m2, r2 = make_mirror(ConstPara(), "Beta River is named after the Gamma Prize.", "Gamma Prize", 3, stub_entailer, avoid=[m.lower()])
    assert m2 is None and r2 == "duplicate"


def test_summarize_handles_four_copies():
    recs = []
    for i in range(3):
        rec, why = enumerate_redundant(ParaChain(), make_q(i), 0, OTHERS, stub_entailer, copies=4)
        if rec:
            recs.append(rec)
    assert recs and set(summarize(recs)["per_k"]) == {"1", "2", "3", "4"}
