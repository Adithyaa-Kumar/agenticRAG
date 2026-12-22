"""Phase 2 search methods (docs/PHASE2_SPEC.md v1). Same Oracle interface as the Phase 1 baselines: a method sees a bundle only through
oracle.ok(S) ("is the pipeline correct when exactly the fault units S are restored?") and is charged per distinct configuration.
Every method returns a family of inclusion-minimal repair sets (frozenset of frozensets).

levelwise      exact without any monotonicity assumption: tests every set that has no repairing proper subset (Apriori-style pruning).
loo_pairs      strong simple baseline: all singletons, then all pairs containing no repairing singleton (cap size 2).
ddmin_one      Zeller-Hildebrandt ddmin on the restore set; returns ONE 1-minimal repair set.
ddmin_enum     all minimal sets by ddmin + exclusion branching (every other minimal set misses at least one unit of a found one);
               exact when repair is monotone in the restored set. `partition` = initial chunks of ddmin.
cluster_ddmin_enum = ddmin_enum with the initial chunks taken from dependence clusters (units that share a specialist slice, or any
               induced cluster), so whole clusters are restored/withheld together before single units are split."""
from __future__ import annotations

from itertools import combinations

from rsets.baselines import Oracle


def levelwise(F, oracle: Oracle):
    F = sorted(F)
    found: list[frozenset] = []
    for k in range(1, len(F) + 1):
        level = [frozenset(c) for c in combinations(F, k) if not any(m <= frozenset(c) for m in found)]
        if not level:
            break
        found += [S for S in level if oracle.ok(S)]
    return frozenset(found)


def loo_pairs(F, oracle: Oracle):
    F = sorted(F)
    ones = [frozenset([u]) for u in F if oracle.ok({u})]
    twos = [frozenset(c) for c in combinations(F, 2) if not any(m <= frozenset(c) for m in ones) and oracle.ok(c)]
    return frozenset(ones + twos)


def _chunks(items: list, groups) -> list[list]:
    """Initial ddmin chunks: one chunk per cluster (restricted to `items`); an even 2-way split when there is no partition or only one cluster."""
    if groups:
        cl = [[u for u in items if u in g] for g in groups]
        cl = [c for c in cl if c]
        covered = {u for c in cl for u in c}
        rest = [u for u in items if u not in covered]
        cl += [[u] for u in rest]
        if len(cl) >= 2:
            return cl
    h = max(1, len(items) // 2)
    return [items[:h], items[h:]] if len(items) > 1 else [items]


def ddmin_one(G, oracle: Oracle, groups=None):
    """ddmin over the set of restored units, starting from G (which must repair). Returns a 1-minimal repairing subset, or None.
    Granularity starts at the dependence clusters (or an even 2-way split) and refines to single units."""
    c = sorted(G)
    if not oracle.ok(c):
        return None
    chunks = _chunks(c, groups)
    while len(c) > 1:
        step = next((list(d) for d in chunks if len(d) < len(c) and oracle.ok(d)), None)          # reduce to one chunk
        if step is not None:
            c, chunks = step, _chunks(step, None)
            continue
        if len(chunks) > 2:                                                                       # reduce to a complement
            step = next(([u for u in c if u not in d] for d in chunks if len(d) < len(c) and [u for u in c if u not in d] and oracle.ok([u for u in c if u not in d])), None)
            if step is not None:
                c, chunks = step, _chunks(step, None)
                continue
        if all(len(d) == 1 for d in chunks):
            break
        chunks = _split(chunks)
    for u in list(c):                                                                             # 1-minimality sweep
        rest = [x for x in c if x != u]
        if rest and oracle.ok(rest):
            c = rest
    return frozenset(c)


def _split(chunks):
    out = []
    for ch in chunks:
        if len(ch) > 1:
            h = len(ch) // 2
            out += [ch[:h], ch[h:]]
        else:
            out.append(ch)
    return out


def ddmin_enum(F, oracle: Oracle, groups=None):
    found, seen, stack = set(), set(), [frozenset(F)]
    while stack:
        G = stack.pop()
        if G in seen:
            continue
        seen.add(G)
        m = ddmin_one(G, oracle, groups)
        if m is None:
            continue
        found.add(m)
        for u in m:
            stack.append(G - {u})
    return frozenset(found)


def cluster_ddmin_enum(F, oracle: Oracle, groups):
    return ddmin_enum(F, oracle, groups)


def is_monotone(table: dict) -> bool:
    """repair is monotone in the restored set: S repairs and S <= T implies T repairs (checked on the exhaustive table)."""
    ok = [S for S, v in table.items() if v]
    return all(table[T] for S in ok for T in table if S <= T)
