"""Stage C diagnosers (docs/STAGE_CD_SPEC.md): published method FAMILIES re-implemented for the v1 agentic-RAG setting (AgenticRAG-FP 2608.20627: coverage, LLM judge,
frozen-hop repair, suffix regeneration; Who&When 2505.00212: All-at-Once / Step-by-Step / Binary Search). Target = the injected hop (1..3); None = abstain (counts wrong).
The judges and probes receive the gold answer and the hop sub-questions (oracle-assisted, as in the published instruments)."""
from __future__ import annotations

import re

from rsets.agent_rag import FINAL_SYS, _evidence_block, _parse
from rsets.c1 import correct

JUDGE_SYS = ("You are a diagnostic judge for a multi-hop question-answering agent. The agent searched a document collection and gave a wrong answer because the "
             "evidence it used for exactly one hop contained a corrupted fact. Reply with exactly one line in the requested format.")
_HOP = re.compile(r"HOP\s*:\s*([123])", re.I)
_YN = re.compile(r"CORRUPTED\s*:\s*(YES|NO)", re.I)
_GRP = re.compile(r"GROUP\s*:\s*([AB])", re.I)


def sub_questions(q: dict) -> list[str]:
    return [st.get("question", f"hop {i}") for i, st in enumerate(q["question_decomposition"], 1)]


def hops_block(q: dict) -> str:
    return "\n".join(f"Hop {i}: {s}" for i, s in enumerate(sub_questions(q), 1))


def render_trace(steps: list[dict], paras: dict[int, dict], answer: str) -> str:
    out = []
    for i, s in enumerate(steps, 1):
        if s["act"] == "search":
            got = "; ".join(f"[{paras[j]['title']}] {paras[j]['text']}" for j in s["got"]) or "(nothing)"
            out.append(f"Step {i}: SEARCH: {s['arg']}\n  Retrieved: {got}")
        else:
            out.append(f"Step {i}: {s['act'].upper()}: {s['arg']}")
    return "\n".join(out) + f"\nFinal answer given: {answer}"


def _ctx(q: dict, gold: str, trace: str) -> str:
    return f"Question: {q['question']}\nThe question needs three hops:\n{hops_block(q)}\nGold answer: {gold}\n\nAgent trace:\n{trace}\n\n"


def coverage(info: list[dict], read: list[int]) -> int | None:
    """Earliest hop whose supporting paragraph the agent read (the 'earliest-hop rule')."""
    return next((h["hop"] for h in info if h["idx"] in set(read)), None)


def judge_aao(llm, q: dict, gold: str, trace: str) -> int | None:
    m = _HOP.search(llm.chat([{"role": "system", "content": JUDGE_SYS}, {"role": "user", "content": _ctx(q, gold, trace) + "Which hop's evidence was corrupted? Reply `HOP: <1, 2 or 3>`."}], max_tokens=20).text)
    return int(m.group(1)) if m else None


def judge_sbs(llm, q: dict, gold: str, trace: str) -> int | None:
    for h in (1, 2, 3):
        m = _YN.search(llm.chat([{"role": "system", "content": JUDGE_SYS}, {"role": "user", "content": _ctx(q, gold, trace) + f"Was the evidence the agent used for hop {h} corrupted? Reply `CORRUPTED: YES` or `CORRUPTED: NO`."}], max_tokens=20).text)
        if m and m.group(1).upper() == "YES":
            return h
    return None


def judge_bin(llm, q: dict, gold: str, trace: str) -> int | None:
    g = _GRP.search(llm.chat([{"role": "system", "content": JUDGE_SYS}, {"role": "user", "content": _ctx(q, gold, trace) + "Is the corrupted hop one of hops 1-2, or hop 3? Reply `GROUP: A` (hop 1 or 2) or `GROUP: B` (hop 3)."}], max_tokens=20).text)
    if not g:
        return None
    if g.group(1).upper() == "B":
        return 3
    m = _HOP.search(llm.chat([{"role": "system", "content": JUDGE_SYS}, {"role": "user", "content": _ctx(q, gold, trace) + "Is it hop 1 or hop 2? Reply `HOP: 1` or `HOP: 2`."}], max_tokens=20).text)
    return int(m.group(1)) if m and m.group(1) in "12" else None


def probe_frozen(llm, q: dict, info: list[dict], read: list[dict], clean_text: dict[int, str], order=(1, 2, 3), budget: int = 3) -> int | None:
    """Frozen-hop repair: restore hop h's paragraph in the RECORDED evidence, hold the rest fixed, re-ask only the final step. First hop that yields a correct answer."""
    for h in list(order)[:budget]:
        idx = info[h - 1]["idx"]
        ev = [dict(p, text=clean_text[p["idx"]]) if p["idx"] == idx else p for p in read]
        out = llm.chat([{"role": "system", "content": FINAL_SYS}, {"role": "user", "content": f"Question: {q['question']}\n\nEvidence read so far:\n{_evidence_block(ev)}"}], max_tokens=40).text
        if correct(_parse(out)[1], q):
            return h
    return None


def probe_regen(run_restored, order=(1, 2, 3), budget: int = 3) -> int | None:
    """Suffix regeneration (here: whole agent re-run) with hop h restored; run_restored(h) -> bool correct. First hop that yields a correct answer."""
    for h in list(order)[:budget]:
        if run_restored(h):
            return h
    return None
