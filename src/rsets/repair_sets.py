"""Exhaustive repair-set enumeration for a bundle and the ground-truth analysis built on it.

State = the set of fault units whose clean text is restored. All 2^|F| states are evaluated; the pipeline's correctness in each
is the ground truth. Minimal repair sets are the inclusion-minimal restored-sets that make the pipeline correct.
"""
from __future__ import annotations

from itertools import combinations
from typing import Iterable

from rsets.pipeline import PipelineCfg, run_pipeline
from rsets.scoring import entity_correct


def key_of(restored: Iterable[str]) -> str:
    return "|".join(sorted(restored))


def all_states(fault_units: list[str], max_units: int = 6) -> list[frozenset]:
    if len(fault_units) > max_units:
        raise ValueError(f"{len(fault_units)} fault units exceed the enumeration cap {max_units}")
    return [frozenset(c) for r in range(len(fault_units) + 1) for c in combinations(sorted(fault_units), r)]


def slice_texts(bundle: dict, restored: frozenset) -> list[list[str]]:
    n = max(u["slice"] for u in bundle["units"]) + 1
    out: list[list[str]] = [[] for _ in range(n)]
    for u in bundle["units"]:
        out[u["slice"]].append(u["clean"] if (u["corrupt"] is None or u["uid"] in restored) else u["corrupt"])
    return out


def evaluate_state(llm, bundle: dict, restored: frozenset, cfg: PipelineCfg, thr: float) -> dict:
    res = run_pipeline(llm, bundle["question"], slice_texts(bundle, restored), cfg)
    return {"answer": res.answer, "correct": entity_correct(res.answer, bundle["gold"], thr), "findings": list(res.findings)}


def enumerate_bundle(llm, bundle: dict, cfg: PipelineCfg, thr: float, max_units: int = 6) -> dict:
    return {key_of(S): evaluate_state(llm, bundle, S, cfg, thr) for S in all_states(bundle["fault_units"], max_units)}


def analyze(outcomes: dict, fault_units: list[str]) -> dict:
    F = sorted(fault_units)
    states = all_states(F, max_units=len(F))
    ok = {S: bool(outcomes[key_of(S)]["correct"]) for S in states}
    empty, full = frozenset(), frozenset(F)
    if not ok[full]:
        return {"status": "base_fail"}
    if ok[empty]:
        return {"status": "absorbed"}
    good = [S for S in states if ok[S]]
    minimal = [S for S in good if not any(T < S for T in good)]
    loo = frozenset(u for u in F if ok[frozenset([u])])
    regime = "unique_singleton" if (len(minimal) == 1 and len(minimal[0]) == 1) else ("unique_joint" if len(minimal) == 1 else "multiple")
    return {"status": "failed", "minimal_sets": sorted(sorted(S) for S in minimal), "regime": regime, "loo_blame": sorted(loo),
            "loo_success": loo in set(minimal), "monotone_violation": any(ok[S] and not ok[T] for S in states for T in states if S < T)}
