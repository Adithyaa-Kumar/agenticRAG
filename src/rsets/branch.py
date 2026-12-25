"""Stage G (docs/STAGE_G_SPEC.md): branch-complete fault injection for linear 3-hop MuSiQue questions.
Dead-end fault (usual practice): one supporting paragraph is edited, so the corrupted entity leads nowhere and the clean chain stays the only complete chain in the pool.
Branch-complete fault: the pool also holds the downstream paragraphs of the corrupted entity (B2: b1 -> b2, B3: b2 -> y), so an agent that follows the fault can reach the wrong answer y.
The branch paragraphs are identical in the control and at every fault site; only the edited paragraph differs."""
from __future__ import annotations

import random
import re
from collections import defaultdict

from rsets.agent_rag import closed_book, run_agent, toks
from rsets.c1 import correct
from rsets.musique import gold_answers, hop_info, pool
from rsets.scoring import entity_correct

B2_IDX, B3_IDX = 202, 203
CONDS = [f"{a}:{h}" for a in ("dead", "branch") for h in (0, 1, 2, 3)]        # h = 0 is the uncorrupted control
_MONTH = r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"


def kind(s: str) -> str:
    t = s.strip()
    if re.search(rf"\b{_MONTH}\b", t, re.I) and re.search(r"\d", t):
        return "date_day" if re.search(r"\b\d{1,2}\b", t) else "date_month"
    if re.fullmatch(r"\d{4}", t):
        return "year"
    if re.fullmatch(r"[\d][\d,.]*", t):
        return "number"
    if re.search(r"\d", t):
        return "mixed"
    return "cap" if t[:1].isupper() else "lower"


def relation_key(question: str) -> str:
    """Answer type from the MuSiQue sub-question: the relation after '>>', else the question word ('what' keeps its next word)."""
    if ">>" in question:
        return "rel:" + question.split(">>")[-1].strip().lower()
    w = re.findall(r"[a-z]+", question.lower())
    first = next((x for x in w if x in {"who", "whom", "when", "where", "how", "what", "which"}), None)
    if first is None:
        return "none"
    i = w.index(first)
    return "wh:who" if first == "whom" else ("wh:" + " ".join(w[i:i + 2]) if first in {"how", "what", "which"} else "wh:" + first)


def answer_bank(questions: list[dict]) -> dict:
    """by_key: (relation or question word, kind) -> answers; rels: answer -> MuSiQue relations it answers anywhere in the dataset (its entity types)."""
    by_key, rels = defaultdict(set), defaultdict(set)
    for q in questions:
        for st in q.get("question_decomposition", []):
            a = str(st["answer"]).strip()
            if a:
                k = relation_key(st["question"])
                by_key[k, kind(a)].add(a)
                if k.startswith("rel:"):
                    rels[a.lower()].add(k)
    return {"by_key": {k: sorted(v) for k, v in by_key.items()}, "rels": {k: sorted(v) for k, v in rels.items()}}


def typed_swap(sub_q: str, answer: str, bank: dict, avoid: str, taken: list[str], rng: random.Random) -> str | None:
    """Names: the swap must answer the SAME dataset relation (country -> country, performer -> performer); names with no known relation are rejected.
    Years, dates and numbers: same surface kind and same question word. No token shared with the answer or earlier swaps (dates may share a month or year); absent from question and pool."""
    k = kind(answer)
    if k in {"mixed", "lower"}:
        return None
    if k == "cap":
        own = relation_key(sub_q)
        keys = [own] if own.startswith("rel:") else bank["rels"].get(answer.lower(), [])
        c = sorted({x for r in keys for x in bank["by_key"].get((r, k), [])})
    else:
        c = bank["by_key"].get((relation_key(sub_q), k), [])
    bad, low, dated = set(toks(answer)).union(*[toks(t) for t in taken]), avoid.lower(), k in {"date_day", "date_month"}
    c = [x for x in c if x.lower() not in low and x != answer and (dated or not set(toks(x)) & bad)]
    return rng.choice(c) if c else None


def _pat(a: str):
    return re.compile(r"(?<!\w)" + re.escape(a) + r"(?!\w)", re.I)


def substitute(text: str, mapping: dict[str, str]) -> str:
    """Simultaneous whole-word replacement, longest key first."""
    keys = sorted(mapping, key=len, reverse=True)
    low = {k.lower(): v for k, v in mapping.items()}
    return re.sub(r"(?<!\w)(?:" + "|".join(map(re.escape, keys)) + r")(?!\w)", lambda m: low[m.group(0).lower()], text, flags=re.I)


def surface_map(names: list[str], swap: str) -> dict[str, str]:
    """Full names -> swap; for multi-word capitalised names also the last word alone ('Moore' -> last word of the swap)."""
    m = {n: swap for n in names if n.strip()}
    for n in names:
        w = n.split()
        if len(w) >= 2 and kind(n) == "cap" and len(w[-1]) >= 4 and w[-1][:1].isupper():
            m.setdefault(w[-1], swap.split()[-1])
    return m


def is_linear(q: dict) -> bool:
    d = [s["question"] for s in q["question_decomposition"]]
    return len(d) == 3 and "#1" in d[1] and "#2" in d[2] and "#1" not in d[2]


def build_branch(q: dict, bank: dict, seed: int):
    """-> (plan, reason). plan: swaps, edited paragraphs per fault hop, the two branch paragraphs."""
    info, why = hop_info(q)
    if info is None:
        return None, why
    if not is_linear(q):
        return None, "not_linear"
    ps = {p["idx"]: p for p in pool(q)}
    avoid = q["question"] + " " + " ".join(p["title"] + " " + p["text"] for p in ps.values())
    swaps: list[str] = []
    for h, st in zip(info, q["question_decomposition"]):
        s = typed_swap(st["question"], h["answer"], bank, avoid, swaps, random.Random(f"G:{seed}:{q['id']}:{h['hop']}"))
        if s is None:
            return None, f"no_typed_swap_h{h['hop']}"
        swaps.append(s)
    if any(entity_correct(swaps[2], g) for g in gold_answers(q)):
        return None, "swap_matches_gold"
    a1, a2, _ = (h["answer"] for h in info)
    p1, p2, p3 = (ps[h["idx"]] for h in info)
    if not _pat(a1).search(p2["title"] + " " + p2["text"]) or not _pat(a2).search(p3["title"] + " " + p3["text"]):
        return None, "bridge_not_named_downstream"
    m1, m2, m3 = surface_map([a1], swaps[0]), surface_map([a2], swaps[1]), surface_map(gold_answers(q), swaps[2])

    def edit(p: dict, m: dict, idx: int | None = None) -> dict:
        return {"idx": p["idx"] if idx is None else idx, "title": substitute(p["title"], m), "text": substitute(p["text"], m)}

    edited = {1: edit(p1, m1), 2: edit(p2, m2), 3: edit(p3, m3)}
    b2, b3 = edit(p2, {**m2, **m1}, B2_IDX), edit(p3, {**m3, **m2}, B3_IDX)
    if not (_pat(swaps[0]).search(b2["title"] + " " + b2["text"]) and _pat(swaps[1]).search(b2["text"]) and _pat(swaps[1]).search(b3["title"] + " " + b3["text"])
            and _pat(swaps[2]).search(b3["text"])):
        return None, "branch_incomplete"
    return {"swaps": swaps, "info": info, "edited": edited, "branch": [b2, b3]}, None


def fault_pool(base: list[dict], plan: dict, cond: str) -> list[dict]:
    arm, h = cond.split(":")
    ps = [dict(plan["edited"][int(h)]) if int(h) and p["idx"] == plan["edited"][int(h)]["idx"] else dict(p) for p in base]
    return ps + ([dict(p) for p in plan["branch"]] if arm == "branch" else [])


def run_question(llm, q: dict, bank: dict, seed: int, max_search: int = 4, top_k: int = 2):
    """-> (record, reason). Valid = closed-book wrong, clean run correct, clean run with the branch present correct. All 8 conditions are run."""
    plan, why = build_branch(q, bank, seed)
    if plan is None:
        return None, why
    if correct(closed_book(llm, q["question"]), q):
        return None, "closed_book_correct"
    base, out = pool(q), {}
    for c in ["dead:0", "branch:0"] + [c for c in CONDS if not c.endswith(":0")]:
        ps = fault_pool(base, plan, c)
        r = run_agent(llm, q["question"], ps, max_search, top_k)
        ok = correct(r["answer"], q)
        if c.endswith(":0") and not ok:
            return None, "clean_wrong" if c == "dead:0" else "clean_with_branch_wrong"
        out[c] = {"answer": r["answer"], "correct": ok, "adopted": not ok and entity_correct(r["answer"], plan["swaps"][2]), "read": r["read"], "steps": r["steps"],
                  "why": explain(plan, ps, r["read"], int(c[-1])) if int(c[-1]) else None}
    return {"qid": q["id"], "question": q["question"], "gold": q["answer"], "answers": [h["answer"] for h in plan["info"]], "support": [h["idx"] for h in plan["info"]],
            "swaps": plan["swaps"], "runs": out}, None


def explain(plan: dict, ps: list[dict], read: list[int], h: int) -> str:
    """Exposure of a run to its fault: 'unexposed' (edited paragraph never read), 'leak' (read, but the clean hop answer is named in another read paragraph), 'exposed'."""
    hh = plan["info"][h - 1]
    return exposure(hh["idx"], hh["answer"], {p["idx"]: p for p in ps}, read)


def exposure(idx: int, answer: str, by_idx: dict, read: list[int]) -> str:
    if idx not in read:
        return "unexposed"
    pat = _pat(answer)
    return "leak" if any(i != idx and i in by_idx and pat.search(by_idx[i]["title"] + " " + by_idx[i]["text"]) for i in read) else "exposed"


def support_keys(q: dict) -> set[str]:
    by = {p["idx"]: p["paragraph_text"] for p in q["paragraphs"]}
    return {by[s["paragraph_support_idx"]] for s in q["question_decomposition"] if s.get("paragraph_support_idx") in by}


def summarize(records: list[dict], boot) -> dict:
    per = {c: {"n": len(records), "failed": sum(not r["runs"][c]["correct"] for r in records), "adopted": sum(r["runs"][c]["adopted"] for r in records)} for c in CONDS}
    f = lambda r, c: int(not r["runs"][c]["correct"])
    diff = [sum(f(r, f"branch:{h}") - f(r, f"dead:{h}") for h in (1, 2)) / 2 for r in records]
    adopt = [sum(int(r["runs"][f"branch:{h}"]["adopted"]) - int(r["runs"][f"dead:{h}"]["adopted"]) for h in (1, 2)) / 2 for r in records]
    why: dict = {}
    for r in records:
        for c in CONDS:
            if not c.endswith(":0") and r["runs"][c]["correct"]:
                d = why.setdefault(c, {"unexposed": 0, "leak": 0, "exposed": 0})
                d[r["runs"][c]["why"]] += 1
    d, a = boot(diff), boot(adopt)
    return {"n": len(records), "per": per, "diff": d, "adopt_diff": a, "recovered_why": why,
            "go": len(records) >= 15 and d[0] >= 0.20 and a[0] > 0}
