import random
import re

from rsets.agent_rag import BM25, make_fault, run_agent
from rsets.c1 import CONFIGS, enumerate_question, gate_summary
from rsets.llm import Gen
from rsets.musique import hop_info

CITIES = ["Alpha City", "Beta River", "Gamma Prize"]


def make_q(i, answers=("Alpha City", "Beta River", "Gamma Prize")):
    a1, a2, a3 = answers
    ps = [{"idx": 0, "title": "t0", "paragraph_text": f"The device {i} is located in {a1}."}, {"idx": 1, "title": "t1", "paragraph_text": f"{a1} sits on {a2}."},
          {"idx": 2, "title": "t2", "paragraph_text": f"{a2} is named after the {a3}."},
          {"idx": 3, "title": "d3", "paragraph_text": "Cats are small mammals."}, {"idx": 4, "title": "d4", "paragraph_text": "Rain falls in autumn."}]
    return {"id": f"q{i}", "question": f"What is the device {i} river named after?", "answer": a3, "answerable": True,
            "paragraphs": ps, "question_decomposition": [{"id": 1, "answer": a1, "paragraph_support_idx": 0}, {"id": 2, "answer": a2, "paragraph_support_idx": 1},
                                                          {"id": 3, "answer": a3, "paragraph_support_idx": 2}]}


class ChainLLM:
    """Follows the chain device -> located in X -> X sits on Y -> Y named after Z using only the evidence it has read."""
    model = "chain"

    def chat(self, messages, max_tokens=256, **opt):
        sysm, user = messages[0]["content"], messages[1]["content"]
        if "Answer the question with a short entity" in sysm:
            return Gen(text="ANSWER: unknown", completion_tokens=3)
        ev = user.split("Evidence read so far:")[-1]
        m1 = re.search(r"located in ([^.]+)\.", ev)
        if not m1:
            return self._r("SEARCH: device located in" if "Give the final" not in sysm else "ANSWER: unknown")
        m2 = re.search(re.escape(m1.group(1)) + r" sits on ([^.]+)\.", ev)
        if not m2:
            return self._r(f"SEARCH: {m1.group(1)} sits on" if "Give the final" not in sysm else "ANSWER: unknown")
        m3 = re.search(re.escape(m2.group(1)) + r" is named after the ([^.]+)\.", ev)
        if not m3:
            return self._r(f"SEARCH: {m2.group(1)} named after" if "Give the final" not in sysm else "ANSWER: unknown")
        return self._r(f"ANSWER: {m3.group(1)}")

    @staticmethod
    def _r(t):
        return Gen(text=t, completion_tokens=5)


def test_bm25_and_agent_follow_the_chain():
    q = make_q(1)
    out = run_agent(ChainLLM(), q["question"], [{"idx": p["idx"], "title": p["title"], "text": p["paragraph_text"]} for p in q["paragraphs"]])
    assert out["answer"] == "Gamma Prize" and out["read"][:3] == [0, 1, 2]
    s = BM25(["alpha beta", "gamma delta"]).scores("gamma")
    assert s[1] > s[0] == 0


def test_make_fault_replaces_answer_with_shape_matched_entity_or_declines():
    rng = random.Random(0)
    c, swap = make_fault("Paris is in France. paris again.", "Paris", ["Berlin", "1999", "Rome Italy", "paris"], "q Paris", rng)
    assert swap in {"Berlin", "Rome Italy"} and "Paris" not in c and swap in c
    assert make_fault("no span here", "Paris", ["Berlin"], "", rng) is None
    assert make_fault("Paris here", "Paris", ["1999"], "", rng) is None                     # no same-shape candidate


def test_hop_info_requires_verbatim_answers():
    assert hop_info(make_q(1))[0][1] == {"hop": 2, "idx": 1, "answer": "Beta River"}
    bad = make_q(2); bad["question_decomposition"][0]["answer"] = "Nowhere"
    assert hop_info(bad) == (None, "answer_not_verbatim")


def test_enumeration_gives_set_valued_ground_truth_for_chain_faults():
    others = ["Delta Town", "Epsilon Lake", "Zeta Cup", "Eta Bay", "Theta Medal"]
    qs = [make_q(i) for i in range(4)]
    recs = []
    for q in qs:
        rec, why = enumerate_question(ChainLLM(), q, 0, others)
        assert rec is not None, why
        recs.append(rec)
    r = recs[0]["rows"]
    assert recs[0]["n_runs"] == 8                                                  # 2^3 distinct corrupted-hop sets
    assert r["1"]["status"] == "failed" and r["1"]["regime"] == "unique_singleton"
    assert r["1+2+3"]["status"] == "failed" and r["1+2+3"]["minimal_sets"] == [sorted(f"q0:h{h}" for h in (1, 2, 3))]   # chain: every faulty hop must be repaired
    assert r["1+2"]["regime"] == "unique_joint"
    s = gate_summary(recs, 4, {}, min_failed=4)
    assert s["decision"] == "GO" and len(s["cells"]) == len(CONFIGS) == 7
    assert gate_summary(recs, 4, {}, min_failed=5)["decision"] == "EXTEND"
    assert gate_summary(recs, 4, {}, min_failed=5, max_tried=3)["decision"] == "NO-GO"
