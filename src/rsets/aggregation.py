"""Parameter-free hypotheses about how the arbiter aggregates the specialists' evidence (docs/DECISIONS D19). Each rule maps a restored set T of
fault units to a predicted 'pipeline correct'. Rules are fixed here BEFORE they are evaluated; nothing is fitted.
A bundle's slice structure: fault units grouped by the specialist slice that reads them."""
from __future__ import annotations

from itertools import combinations


def slices_of(F, bundle) -> dict:
    sl = {u["uid"]: u["slice"] for u in bundle["units"]}
    g: dict = {}
    for u in F:
        g.setdefault(sl[u], set()).add(u)
    return g


def make_rules(F, bundle) -> dict:
    F = frozenset(F)
    g = slices_of(F, bundle)
    n_sl = len(g)
    maj = n_sl // 2 + 1
    tgt = next(u for u in bundle["units"] if u["uid"] == bundle["target_uid"])["slice"]
    return {
        "any_restored": lambda T: len(T) >= 1,
        "all_restored": lambda T: T == F,
        "count_majority": lambda T: 2 * len(T) > len(F),
        "slice_any_majority": lambda T: sum(1 for s in g.values() if s & T) >= maj,
        "slice_full_majority": lambda T: sum(1 for s in g.values() if s <= T) >= maj,
        "target_unit_restored": lambda T: bundle["target_uid"] in T,
        "target_slice_any": lambda T: bool(g.get(tgt, set()) & T),
        "target_and_other_slice": lambda T: bool(g.get(tgt, set()) & T) and any(s & T for k, s in g.items() if k != tgt),
    }


def minimal_family(table: dict) -> frozenset:
    good = [S for S, v in table.items() if v]
    return frozenset(S for S in good if not any(T < S for T in good))


def predicted_table(rule, F) -> dict:
    F = sorted(F)
    return {frozenset(c): bool(rule(frozenset(c))) for k in range(len(F) + 1) for c in combinations(F, k)}
