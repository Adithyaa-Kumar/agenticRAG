import importlib.util
from pathlib import Path

from rsets.agent_rag import run_agent
from rsets.diagnosers import coverage, judge_aao, judge_bin, judge_sbs, probe_frozen, probe_regen, render_trace
from rsets.llm import Gen
from rsets.musique import hop_info, pool
from test_c1 import ChainLLM, make_q

spec = importlib.util.spec_from_file_location("sc", Path(__file__).resolve().parents[1] / "scripts" / "stage_c.py")
sc = importlib.util.module_from_spec(spec); spec.loader.exec_module(sc)

OTHERS = ["Delta Lake", "Echo Hill", "Foxtrot Cup", "Golf Bay", "Hotel Row", "India Moon"]


class JudgeChain(ChainLLM):
    """Chain agent plus a scripted judge that always blames hop 3."""
    def chat(self, messages, max_tokens=256, **opt):
        u = messages[1]["content"]
        if "diagnostic judge" in messages[0]["content"]:
            if "HOP: <1, 2 or 3>" in u:
                return Gen(text="HOP: 3")
            if "GROUP: A" in u:
                return Gen(text="GROUP: B")
            return Gen(text="CORRUPTED: YES" if "hop 3 corrupted" in u else "CORRUPTED: NO")
        return super().chat(messages, max_tokens, **opt)


def test_case_end_to_end_with_fake_llm():
    llm = JudgeChain()
    rec, why = sc.case(llm, make_q(1), OTHERS, 0)
    assert why is None and set(rec["hops"]) == {1, 2, 3}
    h3 = rec["hops"][3]
    assert not h3["correct"] and h3["read_injected"]
    p = h3["pred"]
    assert p["coverage"] == 1 and p["judge_aao"] == 3 and p["judge_bin"] == 3 and p["judge_sbs"] == 3
    assert p["probe_frozen_b3"] == 3 and p["probe_regen_b3"] == 3 and p["probe_frozen_b2"] is None and p["probe_regen_b2"] is None     # budget 2 never tests hop 3
    per = sc.summarize([rec])
    assert per[3]["failed"] == 1 and per[3]["hits"]["probe_frozen_b3"] == 1 and per[3]["hits"]["coverage"] == 0


def test_probes_and_trace_rendering():
    q = make_q(2)
    info, _ = hop_info(q)
    base = pool(q)
    clean_text = {p["idx"]: p["text"] for p in base}
    assert coverage(info, [3, 2, 1]) == 2 and coverage(info, [3]) is None
    out = run_agent(ChainLLM(), q["question"], base)
    tr = render_trace(out["steps"], {p["idx"]: p for p in base}, out["answer"])
    assert "Step 1: SEARCH" in tr and "Final answer given: Gamma Prize" in tr
    assert probe_regen(lambda h: h == 2) == 2 and probe_regen(lambda h: False) is None
