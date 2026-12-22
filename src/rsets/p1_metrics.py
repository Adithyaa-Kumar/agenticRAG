"""Phase 1 metrics and query-level paired bootstrap (docs/PHASE1_SPEC.md v1 sections 3-4)."""
from __future__ import annotations

import numpy as np


def _f1(p, r):
    return 0.0 if p + r == 0 else 2 * p * r / (p + r)


def score(P: frozenset, M: frozenset, F, oracle_ok, regime: str) -> dict:
    inter = len(P & M)
    prec = inter / len(P) if P else 0.0
    rec = inter / len(M)
    UP, UM = frozenset().union(*P) if P else frozenset(), frozenset().union(*M)
    tp = len(UP & UM)
    up, ur = (tp / len(UP) if UP else 0.0), tp / len(UM)
    kmin = min(len(S) for S in M)
    F = frozenset(F)
    valid = (sum(bool(oracle_ok(S & F)) for S in P) / len(P)) if P else 0.0
    return {"exact": float(P == M), "recall": rec, "precision": prec, "f1": _f1(prec, rec), "unit_f1": _f1(up, ur), "valid": valid,
            "min_card_hit": float(any(S in P and len(S) == kmin for S in M)),
            "singleton_ok": float(P == M) if regime == "unique_singleton" else None, "n_answers": len(P)}


def boot_ci(values_by_qid: dict, n: int = 10000, seed: int = 0):
    """Mean and 95% percentile interval, resampling queries with replacement."""
    ks = sorted(values_by_qid)
    if not ks:
        return float("nan"), float("nan"), float("nan")
    v = np.array([values_by_qid[k] for k in ks], dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(v), size=(n, len(v)))
    means = v[idx].mean(axis=1)
    return float(v.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def paired_diff(a_by_qid: dict, b_by_qid: dict):
    common = sorted(set(a_by_qid) & set(b_by_qid))
    return {k: a_by_qid[k] - b_by_qid[k] for k in common}
