"""Mechanism analysis of non-monotone repair on stored enumerations (no model calls).
A 'breaking addition' is a single-unit step S -> S+{u} where S repairs the pipeline and S+{u} does not."""
from __future__ import annotations

from collections import Counter, defaultdict

from rsets.noise import table
from rsets.scoring import entity_correct


def answer_kind(answer: str, gold: str, swap: str) -> str:
    if entity_correct(answer, gold):
        return "gold"
    if entity_correct(answer, swap):
        return "swap"
    return "other"


def analyze_bundle(row: dict, bundle: dict) -> dict:
    F = row["fault_units"]
    t = table(row["outcomes"])
    out = {k: v["answer"] for k, v in ((frozenset(k.split("|")) if k else frozenset(), v) for k, v in row["outcomes"].items())}
    gold, swap = bundle["gold"], bundle["swap"]["entity"]
    meta = {u["uid"]: u for u in bundle["units"]}
    target_slice = meta[bundle["target_uid"]]["slice"]
    ok_sub = lambda T: any(v for S, v in t.items() if S < T)                 # some proper subset repairs
    res = {"fail_kind_violation": Counter(), "fail_kind_normal": Counter(), "step_total": Counter(), "step_break": Counter(),
           "by_k": defaultdict(lambda: [0, 0])}
    for T, v in t.items():
        res["by_k"][len(T)][0] += int(v)
        res["by_k"][len(T)][1] += 1
        if not v and T:
            kind = answer_kind(out[T], gold, swap)
            (res["fail_kind_violation"] if ok_sub(T) else res["fail_kind_normal"])[kind] += 1
        for u in F:
            if u in T:
                continue
            S = T
            label = ("target" if u == bundle["target_uid"] else "copy", "same_slice_as_restored" if any(meta[x]["slice"] == meta[u]["slice"] for x in S) else "new_slice",
                     "target_slice" if meta[u]["slice"] == target_slice else "other_slice")
            if v:                                                             # S repairs: does adding u break it?
                res["step_total"][label] += 1
                res["step_break"][label] += int(not t[S | {u}])
    return res


def merge(parts: list[dict]) -> dict:
    tot = {"fail_kind_violation": Counter(), "fail_kind_normal": Counter(), "step_total": Counter(), "step_break": Counter(), "by_k": defaultdict(lambda: [0, 0])}
    for p in parts:
        for k in ("fail_kind_violation", "fail_kind_normal", "step_total", "step_break"):
            tot[k].update(p[k])
        for k, (a, b) in p["by_k"].items():
            tot["by_k"][k][0] += a
            tot["by_k"][k][1] += b
    return tot
