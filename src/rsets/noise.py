"""Noise audit of non-monotone repair behaviour: is 'restoring a superset fails while a subset succeeds' a real interaction or run-to-run noise?"""
from __future__ import annotations

from rsets.search import is_monotone


def table(outcomes: dict) -> dict:
    return {frozenset(k.split("|")) if k else frozenset(): bool(v["correct"]) for k, v in outcomes.items()}


def violations(t: dict) -> set:
    """(S, T) with S a proper subset of T, S repairs and T does not."""
    return {(S, T) for S, vs in t.items() if vs for T, vt in t.items() if S < T and not vt}


def minimal_sets(t: dict) -> frozenset:
    good = [S for S, v in t.items() if v]
    return frozenset(S for S in good if not any(T < S for T in good))


def audit(first: dict, reruns: list[dict]) -> dict:
    """first/reruns: outcome dicts (key -> {'correct': bool}) over the same states. A violation is 'reproduced' if the same (S,T) pair is a
    violation in EVERY rerun, 'noise' if it is gone in every rerun."""
    t0 = table(first)
    ts = [table(r) for r in reruns]
    v0 = violations(t0)
    flips = [sum(t0[S] != t[S] for S in t0) / len(t0) for t in ts]
    repro = [sum(1 for p in v0 if p in violations(t)) / len(v0) if v0 else 0.0 for t in ts]
    same_min = [minimal_sets(t) == minimal_sets(t0) for t in ts]
    return {"n_states": len(t0), "n_violations_first": len(v0), "state_flip_rate": flips, "violation_reproduced": repro,
            "still_nonmonotone": [not is_monotone(t) for t in ts], "same_minimal_sets": same_min}
