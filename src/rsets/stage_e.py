"""Stage E1 (docs/STAGE_E_SPEC.md): offline probe-policy analysis on the Stage D exhaustive tables. No model calls.
A state is the set of restored copies. The empty state (all corrupt, known fail) and the full state (clean run, known correct) are free; every other state costs one probe.
Budget curves: after b probes the predicted family is the set of inclusion-minimal successes among the probed states plus the free full state (unprobed = fail)."""
from __future__ import annotations

import random
from itertools import combinations

from rsets.baselines import Oracle
from rsets.search import is_monotone

Family = frozenset


def cidx(u: str) -> int:
    return int(u.rsplit(":c", 1)[1])


class ProbeOracle(Oracle):
    """Counts only non-free states, keeps the probe order."""

    def __init__(self, fault_units, table):
        super().__init__(fault_units, table)
        self.log: list[frozenset] = []
        self.seen: dict[frozenset, bool] = {}
        self.free = {frozenset(), frozenset(self.F)}

    def ok(self, S) -> bool:
        S = frozenset(S) & self.F
        if S not in self.seen:
            self.seen[S] = bool(self.table[S])
            if S not in self.free:
                self.log.append(S)
        return self.seen[S]

    @property
    def calls(self) -> int:
        return len(self.log)


def minimal_of(sets) -> Family:
    sets = list(sets)
    return frozenset(S for S in sets if not any(T < S for T in sets))


def family_at(o: ProbeOracle, b: int) -> Family:
    """Predicted family after the first b probes (unprobed = fail)."""
    good = [S for S in o.log[:b] if o.seen[S]] + [frozenset(o.F)]
    return minimal_of(good)


def levelwise_ord(F, o: ProbeOracle, key) -> Family:
    """Exact levelwise search (superset pruning only); `key` orders the sets inside each level. Total probes do not depend on `key`."""
    F = sorted(F, key=cidx)
    found: list[frozenset] = []
    for r in range(1, len(F) + 1):
        level = [frozenset(c) for c in combinations(F, r) if not any(m <= frozenset(c) for m in found)]
        if not level:
            break
        level.sort(key=key)
        found += [S for S in level if o.ok(S)]
    return frozenset(found)


def key_index(S):
    return tuple(sorted(cidx(u) for u in S))


def key_reverse(S):
    return tuple(-i for i in sorted((cidx(u) for u in S), reverse=True))


def key_read(read_units: set):
    """Sets containing more copies the agent read in the all-corrupt run go first; ties by index."""
    return lambda S: (-len(set(S) & read_units), key_index(S))


def gcjr(F, o: ProbeOracle, domain=None) -> Family:
    """GCJR-style (2608.29228): singletons, then pairs containing no successful singleton, size bound q=2. Graph screening prunes nothing among parallel copies,
    so with domain=None this equals loo_pairs. domain=read-set slice is the RAG analogue of the backward slice."""
    D = sorted(F if domain is None else domain, key=cidx)
    ones = [frozenset([u]) for u in D if o.ok({u})]
    twos = [frozenset(c) for c in combinations(D, 2) if not any(m <= frozenset(c) for m in ones) and o.ok(c)]
    return frozenset(ones + twos)


def mono_adaptive(F, o: ProbeOracle, key) -> Family:
    """Assumes repair is monotone in the restored set (success propagates up, failure down). Probes the unknown state closest to mid-size, ties by `key`."""
    F = sorted(F, key=cidx)
    allS = [frozenset(c) for r in range(len(F) + 1) for c in combinations(F, r)]
    st = {frozenset(F): True, frozenset(): False}
    while True:
        unknown = [S for S in allS if S not in st]
        if not unknown:
            break
        S = min(unknown, key=lambda S: (abs(len(S) - len(F) / 2), key(S)))
        v = o.ok(S)
        st[S] = v
        for T in allS:
            if v and S <= T:
                st.setdefault(T, True)
            elif not v and T <= S:
                st.setdefault(T, False)
    return minimal_of([S for S, v in st.items() if v])


def border_lower_bound(F, table: dict):
    """Minimum probes any policy assuming monotone repair needs: the non-free minimal-true plus maximal-false states. None if the table is not monotone."""
    if not is_monotone(table):
        return None
    free = {frozenset(), frozenset(F)}
    good = [S for S, v in table.items() if v]
    mins = {S for S in good if not any(T < S for T in good)}
    bad = [S for S, v in table.items() if not v]
    maxf = {S for S in bad if not any(S < T for T in bad)}
    return len((mins | maxf) - free)


def auc(accs: list[float]) -> float:
    return sum(accs) / len(accs) if accs else 0.0


def curve(o: ProbeOracle, truth: Family, X: int) -> list[int]:
    """exact-family hit (0/1) after b = 1 .. X-1 probes (X = number of unknown states); the policy is run to completion first."""
    return [int(family_at(o, b) == truth) for b in range(1, max(X, 2))]


def boot_ci(vals: list[float], n_boot: int = 10000, seed: int = 0) -> tuple[float, float, float]:
    """mean and 95% percentile bootstrap CI over bundles (one bundle per question per k, so the question is the cluster)."""
    if not vals:
        return 0.0, 0.0, 0.0
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return sum(vals) / n, means[int(0.025 * n_boot)], means[int(0.975 * n_boot) - 1]
