import random
import re
from types import SimpleNamespace

from rsets.branch import CONDS, answer_bank, build_branch, exposure, fault_pool, kind, relation_key, run_question, substitute, summarize, surface_map, typed_swap
from rsets.stage_e import boot_ci

TXT = {0: ("Blue Song", "Blue Song was recorded by Ada Moore."), 1: ("Ada Moore", "Ada Moore was born in Oslo. Moore sang."), 2: ("Oslo", "Oslo was founded in 1048.")}


def _q(qid="3hop1__1_2_3"):
    ps = [{"idx": i, "title": t, "paragraph_text": x} for i, (t, x) in TXT.items()] + [{"idx": i, "title": f"Noise {i}", "paragraph_text": "Nothing relevant here."} for i in range(3, 8)]
    return {"id": qid, "question": "When was the birthplace of the performer of Blue Song founded?", "answer": "1048", "answer_aliases": [], "answerable": True, "paragraphs": ps,
            "question_decomposition": [{"question": "Blue Song >> performer", "answer": "Ada Moore", "paragraph_support_idx": 0}, {"question": "#1 >> place of birth", "answer": "Oslo", "paragraph_support_idx": 1},
                                       {"question": "when was #2 founded", "answer": "1048", "paragraph_support_idx": 2}]}


BANK = answer_bank([_q(), {"question_decomposition": [{"question": "X >> performer", "answer": "Rex Finch"}, {"question": "X >> place of birth", "answer": "Lima"}, {"question": "when was X founded", "answer": "1777"},
                                                      {"question": "X >> record label", "answer": "Acme Records"}]}])


class Follower:
    """Follows the chain strictly from the evidence it has read; a bridge with no evidence gives UNKNOWN."""

    def chat(self, msgs, max_tokens=0, **k):
        u = msgs[1]["content"]
        if "Evidence" not in u:
            return SimpleNamespace(text="ANSWER: nobody")
        def out(t, final="FINAL" in msgs[0]["content"] or "final answer now" in msgs[0]["content"]):
            return SimpleNamespace(text=("ANSWER: UNKNOWN" if final and t.startswith("SEARCH") else t))
        m = re.search(r"recorded by ([A-Z]\w+ [A-Z]\w+)", u)
        if not m:
            return out("SEARCH: Blue Song recorded")
        b = re.search(re.escape(m.group(1)) + r" was born in (\w+)", u)
        if not b:
            return out(f"SEARCH: {m.group(1)} born")
        y = re.search(re.escape(b.group(1)) + r" was founded in (\d+)", u)
        return out(f"ANSWER: {y.group(1)}" if y else f"SEARCH: {b.group(1)} founded")


class Shortcut(Follower):
    def chat(self, msgs, max_tokens=0, **k):
        return SimpleNamespace(text="ANSWER: 1048") if "Evidence" in msgs[1]["content"] else SimpleNamespace(text="ANSWER: nobody")


def test_kinds_and_relations():
    assert [kind(x) for x in ("February 7, 2018", "June 1941", "1952", "7,531", "Pete Rose", "22", "four-year", "KUAT-TV 6")] == ["date_day", "date_month", "year", "number", "cap", "number", "lower", "mixed"]
    assert relation_key("#1 >> record label") == "rel:record label" and relation_key("How many people") == "wh:how many" and relation_key("When did") == "wh:when"


def test_swap_keeps_type_and_rejects_untyped_names():
    r = random.Random(0)
    assert typed_swap("Blue Song >> performer", "Ada Moore", BANK, "", [], r) == "Rex Finch"
    assert typed_swap("what is it", "Islam", BANK, "", [], r) is None
    assert typed_swap("Blue Song >> performer", "Ada Moore", BANK, "about Rex Finch", [], r) is None


def test_substitute_is_simultaneous_and_maps_surnames():
    assert substitute("A then B", {"A": "B", "B": "C"}) == "B then C"
    assert substitute("Ada Moore. Moore sang.", surface_map(["Ada Moore"], "Rex Finch")) == "Rex Finch. Finch sang."


def test_plan_branch_identical_across_sites_and_one_edit():
    q = _q()
    plan, why = build_branch(q, BANK, 0)
    assert why is None and plan["swaps"] == ["Rex Finch", "Lima", "1777"]
    base = [{"idx": p["idx"], "title": p["title"], "text": p["paragraph_text"]} for p in q["paragraphs"]]
    for c in CONDS:
        ps = fault_pool(base, plan, c)
        h = int(c[-1])
        assert sum(a != b for a, b in zip(base, ps)) == int(h > 0)
        assert [p["idx"] for p in ps[len(base):]] == ([202, 203] if c.startswith("branch") else [])
    assert plan["branch"][0]["text"] == "Rex Finch was born in Lima. Finch sang." and plan["branch"][1]["text"] == "Lima was founded in 1777."


def test_faithful_agent_adopts_injected_answer_only_with_branch():
    rec, why = run_question(Follower(), _q(), BANK, 0)
    assert why is None
    r = rec["runs"]
    assert r["dead:0"]["correct"] and r["branch:0"]["correct"]
    assert all(r[f"branch:{h}"]["adopted"] for h in (1, 2, 3)) and not any(r[f"dead:{h}"]["adopted"] for h in (1, 2)) and r["dead:3"]["adopted"]


def test_shortcut_agent_shows_no_effect_and_is_marked_unexposed():
    rec, _ = run_question(Shortcut(), _q(), BANK, 0)
    s = summarize([rec] * 15, lambda v: boot_ci(v, 200))
    assert s["diff"][0] == 0 and not s["go"] and s["recovered_why"]["dead:1"] == {"unexposed": 15, "leak": 0, "exposed": 0}


def test_exposure_classes():
    d = {1: {"title": "", "text": "x"}, 2: {"title": "Oslo", "text": ""}}
    assert exposure(1, "Oslo", d, [2]) == "unexposed" and exposure(1, "Oslo", d, [1, 2]) == "leak" and exposure(1, "Oslo", d, [1]) == "exposed"
