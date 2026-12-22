"""Phase 1 baselines (docs/PHASE1_SPEC.md v1). Every method sees the bundle only through an `Oracle` that answers
"is the pipeline correct when exactly these fault units are restored?" and counts the distinct configurations it asked for.
A method returns a family (frozenset of frozensets of unit ids); an empty family means "no answer"."""
from __future__ import annotations

import hashlib
import random
import re
from itertools import permutations
from math import factorial

Family = frozenset


class Oracle:
    """Lookup over the exhaustively enumerated states of ONE bundle. Restoring a clean unit is a no-op, so queries are reduced to S ∩ F;
    `calls` counts distinct reduced states = distinct pipeline configurations a live run would have to execute."""

    def __init__(self, fault_units, table):
        self.F = frozenset(fault_units)
        self.table = table
        self.asked: set[frozenset] = set()

    def ok(self, S) -> bool:
        S = frozenset(S) & self.F
        self.asked.add(S)
        return bool(self.table[S])

    @property
    def calls(self) -> int:
        return len(self.asked)


def table_from_outcomes(outcomes: dict) -> dict:
    return {frozenset(k.split("|")) if k else frozenset(): bool(v["correct"]) for k, v in outcomes.items()}


def loo_restore(F, oracle: Oracle) -> Family:
    return frozenset(frozenset([u]) for u in sorted(F) if oracle.ok({u}))


def predict_all(F, oracle: Oracle) -> Family:
    oracle.ok(set(F))
    return frozenset([frozenset(F)])


def random_single(F, oracle: Oracle, bundle_id: str, seed: int = 0) -> Family:
    rng = random.Random(f"{seed}:{bundle_id}")
    u = rng.choice(sorted(F))
    oracle.ok({u})
    return frozenset([frozenset([u])])


def shapley_sampled(F, oracle: Oracle, bundle_id: str, B: int = 10, seed: int = 0):
    """Permutation-sampling Shapley of v(S) = 1[pipeline correct], then a greedy repair set (units by descending value until correct)."""
    F = sorted(F)
    rng = random.Random(f"{seed}:{bundle_id}:shap")
    phi = {u: 0.0 for u in F}
    for _ in range(B):
        perm = F[:]
        rng.shuffle(perm)
        S, prev = set(), oracle.ok(set())
        for u in perm:
            S.add(u)
            cur = oracle.ok(S)
            phi[u] += (cur - prev) / B
            prev = cur
    order = sorted(F, key=lambda u: (-phi[u], u))
    S = set()
    for u in order:
        S.add(u)
        if oracle.ok(S):
            return phi, frozenset([frozenset(S)])
    return phi, frozenset()


def exact_shapley(F, table) -> dict:
    """Reference only (needs the whole table)."""
    F = sorted(F)
    n = len(F)
    phi = {}
    for u in F:
        rest = [x for x in F if x != u]
        tot = 0.0
        for r in range(len(rest) + 1):
            from itertools import combinations
            for c in combinations(rest, r):
                S = frozenset(c)
                tot += factorial(r) * factorial(n - r - 1) / factorial(n) * (table[S | {u}] - table[S])
        phi[u] = tot
    return phi


# ---------------------------------------------------------------- LLM judge
def judge_layout(bundle: dict, seed: int = 0):
    """Show the faulty-state units grouped by specialist with seeded-shuffled ids so that position never reveals the injected unit."""
    rng = random.Random(f"{seed}:{bundle['bundle_id']}:judge")
    units = list(bundle["units"])
    rng.shuffle(units)
    idmap, lines, k = {}, [], 0
    n = max(u["slice"] for u in units) + 1
    for s in range(n):
        lines.append(f"Specialist {s + 1}:")
        for u in units:
            if u["slice"] == s:
                k += 1
                idmap[f"U{k}"] = u["uid"]
                lines.append(f"  [U{k}] {u['corrupt'] if u['corrupt'] is not None else u['clean']}")
    return "\n".join(lines), idmap


def judge_messages(template: dict, bundle: dict, pipeline_answer: str, seed: int = 0):
    layout, idmap = judge_layout(bundle, seed)
    user = template["user"].format(question=bundle["question"], evidence=layout, answer=pipeline_answer, gold=bundle["gold"])
    return [{"role": "system", "content": template["system"]}, {"role": "user", "content": user}], idmap


def parse_judge(text: str, idmap: dict) -> Family:
    """'FIX: U2, U5' -> {{uid(U2), uid(U5)}}; 'FIX: NONE' or unparsable -> empty family. Ids not in the layout are dropped."""
    m = re.search(r"FIX\s*:\s*(.*)", text or "", flags=re.I)
    if not m:
        return frozenset()
    ids = [i.upper() for i in re.findall(r"U\d+", m.group(1), flags=re.I)]
    uids = frozenset(idmap[i] for i in ids if i in idmap)
    return frozenset([uids]) if uids else frozenset()


def stable_hash(s: str) -> str:
    return hashlib.sha1(s.encode()).hexdigest()[:8]
