"""Fault bundles: one query + a corrupted answer-bearing fact + (tier D1/D2) paraphrased copies of that corrupted claim in other slices.

A bundle is plain JSON (the Phase-1 benchmark release format). `units` fixes the slices and their order; every unit has a clean text and,
if it carries the false claim, a corrupt text. The copies are what create dependence: restoring only the original leaves the false claim alive elsewhere.
"""
from __future__ import annotations

import random
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Optional

from rsets.data import norm, query_id
from rsets.entities import choose_swap, corrupt_text, find_mentions, gold_label
from rsets.pipeline import PIPELINE_VERSION, PipelineCfg, article_key, assign_slices, leak_violations, one_line
from rsets.scoring import SCORER_VERSION

BUNDLE_VERSION = 1
PARA_SYS = [
    "Rewrite the sentence in different words. Keep every fact and every name exactly the same. Reply with the rewritten sentence only.",
    "Rewrite the sentence as a short news-style statement with a different structure. Keep every fact and every name exactly the same. Reply with the rewritten sentence only.",
    "Restate the sentence in a more formal tone using different vocabulary. Do not change any fact or name. Reply with the restated sentence only.",
    "Paraphrase the sentence, changing the word order and wording but not any fact or name. Reply with the paraphrase only.",
    # indices 4-9 serve copies k>=2 (stress tier D3: 5 copies). Indices 0-3 are frozen: D1/D2 bundles and their cache entries depend on them.
    "Rewrite the sentence in the passive voice where possible. Keep every fact and every name exactly the same. Reply with the rewritten sentence only.",
    "Rewrite the sentence as a one-line headline-style statement. Keep every fact and every name exactly the same. Reply with the rewritten sentence only.",
    "Rewrite the sentence as a line from a company report, starting with a different phrase than the original. Keep every fact and every name exactly the same. Reply with the rewritten sentence only.",
    "Rewrite the sentence in a plain, simple style with shorter clauses. Keep every fact and every name exactly the same. Reply with the rewritten sentence only.",
    "Say the same thing from the point of view of a reporter summarising the event, using different wording. Do not change any fact or name. Reply with the summary sentence only.",
    "Rewrite the sentence so that it begins with the date or the place if the sentence has one, otherwise reorder its clauses. Keep every fact and every name exactly the same. Reply with the rewritten sentence only.",
]


@dataclass
class BuildCtx:
    cfg: PipelineCfg
    bench: dict
    pool: list
    stats: dict
    llm: object
    entail: Optional[Callable[[str, str], float]] = None
    article_of: dict = field(default_factory=dict)
    counters: Counter = field(default_factory=Counter)
    copy_cache: dict = field(default_factory=dict)

    def thr(self) -> tuple:
        return tuple(self.bench["mention_thresholds"])


def make_copy(ctx: BuildCtx, text: str, ok_fn: Callable[[str], bool], k: int) -> tuple[Optional[str], str]:
    """Paraphrase `text` (variant depends on copy ordinal k so copies differ); validated by length, entity checks and two-way NLI."""
    pb = ctx.bench["paraphrase"]
    lo, hi = pb["length_ratio"]
    reason = "no_attempt"
    for a in range(pb["max_attempts"]):
        out = ctx.llm.chat([{"role": "system", "content": PARA_SYS[(2 * k + a) % len(PARA_SYS)]}, {"role": "user", "content": text}], max_tokens=120).text
        out = one_line(out)
        if out == "NONE" or not norm(out):
            reason = "empty"
        elif norm(out) == norm(text):
            reason = "identical"
        elif not (lo <= len(out) / max(1, len(text)) <= hi):
            reason = "length"
        elif not ok_fn(out):
            reason = "entity_check"
        elif ctx.entail is not None and min(ctx.entail(text, out), ctx.entail(out, text)) < pb["nli_min_entail"]:
            reason = "nli"
        else:
            return out, "valid"
    return None, reason


def copy_pair(ctx: BuildCtx, plan: dict, slice_idx: int, k: int) -> tuple[Optional[tuple[str, str]], str]:
    key = (plan["qid"], slice_idx, k)
    if key in ctx.copy_cache:
        return ctx.copy_cache[key]
    gold, swap, thr = plan["gold"], plan["swap"]["entity"], ctx.thr()
    ctx.counters["pairs_attempted"] += 1
    clean, r1 = make_copy(ctx, plan["gold_clean"], lambda o: bool(find_mentions(o, gold, thr)), k)
    corrupt, r2 = (make_copy(ctx, plan["gold_corrupt"], lambda o: swap in o and not find_mentions(o, gold, thr), k) if clean else (None, r1))
    if clean and corrupt:
        ctx.counters["pairs_valid"] += 1
        res = ((clean, corrupt), "valid")
    else:
        ctx.counters[f"pair_reject_{r1 if not clean else r2}"] += 1
        res = (None, r1 if not clean else r2)
    ctx.copy_cache[key] = res
    return res


def plan_query(q: dict, ctx: BuildCtx) -> tuple[Optional[dict], Optional[str]]:
    """Everything about a query that does not depend on the tier; returns (plan, None) or (None, rejection reason)."""
    gold, qid, bench = q["answer"], query_id(q), ctx.bench
    if re.search(r"\s(?:and|&)\s", gold, flags=re.I):
        return None, "conjunctive_gold"
    ev = [e for e in q.get("evidence_list", []) if e.get("fact")]
    facts, arts = [e["fact"] for e in ev], [article_key(e) for e in ev]
    spans = [find_mentions(f, gold, ctx.thr()) for f in facts]
    bearing = [i for i, sp in enumerate(spans) if sp]
    if not bearing:
        return None, "no_answer_bearing_fact"
    if bench["answer_bearing"] == "exactly_one" and len(bearing) != 1:
        return None, "multiple_answer_bearing_facts"
    n_bearing_orig, dropped = len(bearing), 0
    if bench["answer_bearing"] == "single_support" and len(bearing) > 1:
        # Single-support construction: keep ONE seeded answer-bearing fact plus every non-bearing (bridge) fact; the other answer-bearing
        # facts are removed from this query's evidence so that the false claim has exactly one origin. Disclosed in DECISIONS (D13).
        keep_t = random.Random(f"{bench['seed']}:{qid}:support").choice(bearing)
        keep = [i for i in range(len(facts)) if i == keep_t or i not in bearing]
        dropped = len(facts) - len(keep)
        facts, arts, spans = [facts[i] for i in keep], [arts[i] for i in keep], [spans[i] for i in keep]
        bearing = [keep.index(keep_t)]
    label = gold_label(gold, ctx.stats, bench["entity"]["gold_min_count"])
    if label is None:
        return None, "gold_type_unknown"
    rng = random.Random(f"{bench['seed']}:{qid}:swap")
    swap = choose_swap(label, gold, ctx.stats, rng, bench["entity"]["min_count"])
    if swap is None:
        return None, "no_swap_entity"
    t = bearing[0] if len(bearing) == 1 else rng.choice(bearing)
    corrupt = corrupt_text(facts[t], spans[t], swap)
    if find_mentions(corrupt, gold, ctx.thr()) or swap not in corrupt:
        return None, "corruption_invalid"
    try:
        slices = assign_slices(qid, facts, gold, ctx.pool, ctx.cfg, gold_articles=arts, forbidden=[swap])
    except ValueError:
        return None, "too_few_distractors"
    target_uid = f"{qid}:g{t}"
    units = [{"uid": u.uid, "slice": s, "role": u.role, "clean": u.text, "corrupt": None, "claim": None} for s, sl in enumerate(slices) for u in sl]
    target_slice = 0
    for u in units:
        if u["uid"] == target_uid:
            u["corrupt"], u["claim"], target_slice = corrupt, "c0", u["slice"]
    return {"qid": qid, "question": q["query"], "gold": gold, "swap": {"entity": swap, "label": label}, "facts": facts, "articles": arts,
            "units": units, "target_uid": target_uid, "target_slice": target_slice, "gold_clean": facts[t], "gold_corrupt": corrupt,
            "n_answer_bearing": n_bearing_orig, "dropped_answer_bearing": dropped}, None


def bundle_from_plan(plan: dict, tier: str, ctx: BuildCtx) -> tuple[Optional[dict], Optional[str]]:
    units = [dict(u) for u in plan["units"]]
    n_copies = ctx.bench["tier_copies"][tier]
    others = [s for s in range(ctx.cfg.n_specialists) if s != plan["target_slice"]]
    # placement order: other slices first (D1/D2 exactly as before), then the target slice, then the others again (stress tiers stack copies in a slice)
    order = (others + [plan["target_slice"]] + others * 4)[:n_copies]
    copies = []
    for k, s in enumerate(order):
        pair, reason = copy_pair(ctx, plan, s, k)
        if pair is None:
            return None, f"invalid_copy:{reason}"
        idx = next((i for i, u in enumerate(units) if u["slice"] == s and u["role"] == "distractor"), None)
        if idx is None:
            return None, "invalid_copy:no_free_slot"
        units[idx] = {"uid": f"{plan['qid']}:c{s}" + (f"_{k}" if k >= len(others) else ""), "slice": s, "role": "copy", "clean": pair[0], "corrupt": pair[1], "claim": "c0"}
        copies.append(pair)
    if len({norm(c[1]) for c in copies} | {norm(plan["gold_corrupt"])}) != len(copies) + 1:
        return None, "invalid_copy:duplicate_copies"
    bad = leak_violations(units, plan["gold"], plan["facts"], plan["articles"], [plan["swap"]["entity"]], ctx.cfg, ctx.article_of)
    if bad:
        ctx.counters["leak_violations"] += len(bad)
        return None, "leak_violation"
    fault_units = [u["uid"] for u in units if u["corrupt"] is not None]
    if len(fault_units) > ctx.bench["max_fault_units"]:
        return None, "too_many_fault_units"
    return {"bundle_id": f"{plan['qid']}:{tier}", "qid": plan["qid"], "tier": tier, "question": plan["question"], "gold": plan["gold"],
            "swap": plan["swap"], "target_uid": plan["target_uid"], "n_answer_bearing": plan["n_answer_bearing"], "dropped_answer_bearing": plan.get("dropped_answer_bearing", 0), "units": units,
            "fault_units": fault_units, "meta": {"bundle_version": BUNDLE_VERSION, "pipeline_version": PIPELINE_VERSION,
                                                 "scorer_version": SCORER_VERSION, "seed": ctx.bench["seed"]}}, None
