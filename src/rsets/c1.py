"""C1 enumeration: per question, all fault configurations over hops {1,2,3} with exhaustive restore states, built from at most 8 distinct runs
(a run is identified by the set of hops whose paragraph is currently corrupted)."""
from __future__ import annotations

import random
from itertools import combinations

from rsets.agent_rag import closed_book, make_fault, run_agent, run_notes_agent
from rsets.musique import gold_answers, hop_info, pool
from rsets.repair_sets import analyze, key_of
from rsets.scoring import entity_correct

CONFIGS = [frozenset(c) for r in (1, 2, 3) for c in combinations((1, 2, 3), r)]


def correct(pred: str, q: dict) -> bool:
    return any(entity_correct(pred, g) for g in gold_answers(q))


def build_faults(q: dict, info: list[dict], other_answers: list[str], seed: int, variant: str = "paragraph"):
    """{hop: (corrupt_text, swap)} or (None, reason). variant 'notes': the fault is the swap of the hop answer inside the agent's note (text = the answer itself)."""
    texts = {p["idx"]: p["paragraph_text"] for p in q["paragraphs"]}
    avoid = q["question"] + " " + " ".join(texts.values())
    faults = {}
    for h in info:
        rng = random.Random(f"{seed}:{q['id']}:{h['hop']}")
        r = make_fault(h["answer"] if variant == "notes" else texts[h["idx"]], h["answer"], other_answers, avoid, rng)
        if r is None:
            return None, "no_swap_or_span"
        faults[h["hop"]] = r
    return faults, None


def enumerate_question(llm, q: dict, seed: int, other_answers: list[str], max_search: int = 4, top_k: int = 2, variant: str = "paragraph"):
    """Returns (record, reason). record: clean run, per-config rows ready for analyze(), funnel facts."""
    info, why = hop_info(q)
    if info is None:
        return None, why
    if correct(closed_book(llm, q["question"]), q):
        return None, "closed_book_correct"
    base = pool(q)
    runs = {}

    def run(corrupt: frozenset):
        if corrupt not in runs:
            if variant == "notes":
                ov = {h: (info[h - 1]["answer"], faults[h][1]) for h in corrupt}
                r = run_notes_agent(llm, q["question"], base, ov, max_search, top_k)
            else:
                ps = [dict(p) for p in base]
                for h in corrupt:
                    idx = info[h - 1]["idx"]
                    for p in ps:
                        if p["idx"] == idx:
                            p["text"] = faults[h][0]
                r = run_agent(llm, q["question"], ps, max_search, top_k)
            runs[corrupt] = {"answer": r["answer"], "correct": correct(r["answer"], q), "read": r["read"], "applied": r.get("applied", []),
                             "n_search": sum(s["act"] == "search" for s in r["steps"])}
        return runs[corrupt]

    faults = {}
    clean = run(frozenset())
    if not clean["correct"]:
        return None, "clean_wrong"
    faults, why = build_faults(q, info, other_answers, seed, variant)
    if faults is None:
        return None, why
    rows = {}
    for H in CONFIGS:
        units = [f"{q['id']}:h{h}" for h in sorted(H)]
        outcomes = {}
        for r in range(len(H) + 1):
            for S in combinations(sorted(H), r):
                S = frozenset(S)
                o = run(H - S)
                outcomes[key_of(f"{q['id']}:h{h}" for h in S)] = {"answer": o["answer"], "correct": o["correct"], "findings": [], "read": o["read"], "applied": o["applied"]}
        rows["+".join(map(str, sorted(H)))] = {"bundle_id": f"{q['id']}:H{''.join(map(str, sorted(H)))}", "qid": q["id"], "tier": f"k{len(H)}", "config": sorted(H),
                                              "fault_units": units, "gold": q["answer"], "outcomes": outcomes, **analyze(outcomes, units)}
    return {"qid": q["id"], "clean": clean, "swaps": {h: faults[h][1] for h in faults}, "rows": rows, "n_runs": len(runs)}, None


def gate_summary(records: list[dict], n_sampled: int, funnel: dict, min_failed: int = 20, max_tried: int = 700) -> dict:
    cells = {}
    for H in CONFIGS:
        k = "+".join(map(str, sorted(H)))
        rs = [r["rows"][k] for r in records]
        st = {s: sum(1 for r in rs if r["status"] == s) for s in ("failed", "absorbed", "base_fail")}
        reg = {g: sum(1 for r in rs if r.get("regime") == g) for g in ("unique_singleton", "unique_joint", "multiple")}
        cells[k] = {"n": len(rs), **st, "regimes": reg}
    n_u = len(records)
    need, tried = {}, {}
    for k, c in cells.items():
        rate = c["failed"] / max(1, n_u)
        need[k] = None if rate == 0 else int(-(-min_failed // rate))                    # usable questions needed
        tried[k] = None if need[k] is None else int(-(-need[k] * n_sampled // max(1, n_u)))   # questions to TRY at the current usable rate
    ok = all(c["failed"] >= min_failed for c in cells.values())
    reachable = all(v is not None and v <= max_tried for v in tried.values())
    return {"n_sampled": n_sampled, "n_usable": n_u, "funnel": funnel, "cells": cells, "usable_questions_needed": need, "questions_to_try": tried, "min_failed": min_failed,
            "max_tried": max_tried, "decision": "GO" if ok else ("EXTEND" if reachable else "NO-GO")}


def propagation_summary(records: list[dict], min_structure: float = 0.30, min_failed_k2: int = 20, min_applied: float = 0.80) -> dict:
    """Pre-registered gate of the notes agent (docs/C1V2_SPEC.md). structure = share of FAILED k>=2 bundles whose regime is not unique_singleton."""
    single = {}
    for h in (1, 2, 3):
        rs = [r["rows"][str(h)] for r in records]
        applied = sum(1 for r in rs if h in r["outcomes"][""].get("applied", []))
        single[h] = {"n": len(rs), "applied": applied, "failed": sum(1 for r in rs if r["status"] == "failed"), "absorbed": sum(1 for r in rs if r["status"] == "absorbed")}
    reg = {"unique_singleton": 0, "unique_joint": 0, "multiple": 0}
    for H in CONFIGS:
        if len(H) < 2:
            continue
        for r in records:
            row = r["rows"]["+".join(map(str, sorted(H)))]
            if row["status"] == "failed":
                reg[row["regime"]] = reg.get(row["regime"], 0) + 1
    nf = sum(reg.values())
    structure = (reg["unique_joint"] + reg["multiple"]) / nf if nf else 0.0
    ok_applied = all(v["n"] and v["applied"] / v["n"] >= min_applied for v in single.values())
    return {"n_usable": len(records), "single": single, "k2plus_failed": nf, "k2plus_regimes": reg, "structure_rate": structure,
            "checks": {"structure": structure >= min_structure, "enough_failed": nf >= min_failed_k2, "applied": ok_applied},
            "decision": "PROPAGATION-OK" if (structure >= min_structure and nf >= min_failed_k2 and ok_applied) else "NOT-OK"}
