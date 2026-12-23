import re

from rsets.agent_rag import apply_note_faults, run_notes_agent
from rsets.c1 import CONFIGS, enumerate_question, propagation_summary
from rsets.llm import Gen
from test_c1 import make_q

OTHERS = ["Delta Lake", "Echo Hill", "Foxtrot Cup", "Golf Bay", "Hotel Row", "India Moon"]


class NotesChainLLM:
    """Reader copies the new passages into a NOTE; the agent follows the chain using notes only."""
    model = "notes-chain"

    def chat(self, messages, max_tokens=256, **opt):
        sysm, user = messages[0]["content"], messages[1]["content"]
        if "Answer the question with a short entity" in sysm:
            return Gen(text="ANSWER: unknown", completion_tokens=3)
        if "read new passages" in sysm:
            sents = re.findall(r"\[\d+\] [^:]+: ([^\n]+)", user.split("New passages:")[-1])
            return Gen(text="NOTE: " + " ".join(sents), completion_tokens=9)
        ev = user.split("Notes so far:")[-1]
        final = "Give the final" in sysm
        m1 = re.search(r"located in ([^.]+)\.", ev)
        if not m1:
            return Gen(text="ANSWER: unknown" if final else "SEARCH: device located in", completion_tokens=5)
        m2 = re.search(re.escape(m1.group(1)) + r" sits on ([^.]+)\.", ev)
        if not m2:
            return Gen(text="ANSWER: unknown" if final else f"SEARCH: {m1.group(1)} sits on", completion_tokens=5)
        m3 = re.search(re.escape(m2.group(1)) + r" is named after the ([^.]+)\.", ev)
        if not m3:
            return Gen(text="ANSWER: unknown" if final else f"SEARCH: {m2.group(1)} named after", completion_tokens=5)
        return Gen(text=f"ANSWER: {m3.group(1)}", completion_tokens=5)


def paras(q):
    return [{"idx": p["idx"], "title": p["title"], "text": p["paragraph_text"]} for p in q["paragraphs"]]


def test_apply_note_faults_whole_word_and_reports_hops():
    n, hit = apply_note_faults("Alpha City sits on Beta River. Alpha Cityx stays.", {1: ("Alpha City", "Delta Lake"), 2: ("Zzz", "Q")})
    assert n == "Delta Lake sits on Beta River. Alpha Cityx stays." and hit == {1}


def test_notes_agent_clean_and_final_hop_fault():
    q = make_q(2)
    assert run_notes_agent(NotesChainLLM(), q["question"], paras(q))["answer"] == "Gamma Prize"
    out = run_notes_agent(NotesChainLLM(), q["question"], paras(q), {3: ("Gamma Prize", "Hotel Row")})
    assert out["answer"] == "Hotel Row" and out["applied"] == [3]


def test_enumerate_notes_variant_structure_and_summary():
    recs = []
    for i in range(1, 4):
        rec, why = enumerate_question(NotesChainLLM(), make_q(i), 0, OTHERS, variant="notes")
        assert why is None and rec["clean"]["correct"] and rec["n_runs"] <= 8
        assert set(rec["rows"]) == {"+".join(map(str, sorted(H))) for H in CONFIGS}
        assert rec["rows"]["3"]["status"] == "failed" and "applied" in rec["rows"]["3"]["outcomes"][""]
        recs.append(rec)
    s = propagation_summary(recs)
    assert s["single"][3]["applied"] == 3 and s["decision"] in {"PROPAGATION-OK", "NOT-OK"} and 0 <= s["structure_rate"] <= 1
