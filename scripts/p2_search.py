#!/usr/bin/env python3
"""Phase 2: cluster-level counterfactual search vs strong baselines (docs/PHASE2_SPEC.md v1). Runs as lookups into the stored enumeration;
no model calls. Calls = distinct restore configurations a live run would execute."""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from p1_baselines import fmt, table  # noqa: E402
from rsets.baselines import Oracle, loo_restore, shapley_sampled, table_from_outcomes  # noqa: E402
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.p1_metrics import boot_ci, paired_diff, score  # noqa: E402
from rsets.search import cluster_ddmin_enum, ddmin_enum, ddmin_one, is_monotone, levelwise, loo_pairs  # noqa: E402

METHODS = ["loo_restore", "shapley_b10", "loo_pairs", "levelwise", "ddmin_one", "ddmin_enum", "random_cluster_ddmin_enum", "cluster_ddmin_enum"]
METRICS = ["exact", "recall", "valid"]


def slice_groups(F, bundle):
    sl = {u["uid"]: u["slice"] for u in bundle["units"]}
    g = defaultdict(set)
    for u in F:
        g[sl[u]].add(u)
    return [g[k] for k in sorted(g)]


def random_groups(groups, F, key):
    """Same cluster sizes, units assigned at random: the control for 'does the cluster structure matter'."""
    rng = random.Random(key)
    units = sorted(F)
    rng.shuffle(units)
    out, i = [], 0
    for g in groups:
        out.append(set(units[i:i + len(g)]))
        i += len(g)
    return out


def run(rows, bundles, seed, B):
    out = []
    for r in rows:
        if r["status"] != "failed":
            continue
        F, t = r["fault_units"], table_from_outcomes(r["outcomes"])
        M = frozenset(frozenset(s) for s in r["minimal_sets"])
        okf = lambda S, t=t: t[frozenset(S)]
        groups = slice_groups(F, bundles[r["bundle_id"]])
        rgroups = random_groups(groups, F, f"{seed}:{r['bundle_id']}")
        mono = is_monotone(t)
        fams = {}
        runs = {"loo_restore": lambda o: loo_restore(F, o), "shapley_b10": lambda o: shapley_sampled(F, o, r["bundle_id"], B, seed)[1],
                "loo_pairs": lambda o: loo_pairs(F, o), "levelwise": lambda o: levelwise(F, o),
                "ddmin_one": lambda o: frozenset([ddmin_one(F, o, groups)]),
                "ddmin_enum": lambda o: ddmin_enum(F, o), "random_cluster_ddmin_enum": lambda o: cluster_ddmin_enum(F, o, rgroups),
                "cluster_ddmin_enum": lambda o: cluster_ddmin_enum(F, o, groups)}
        for m in METHODS:
            o = Oracle(F, t)
            P = runs[m](o)
            s = score(P, M, F, okf, r["regime"])
            out.append({"bundle_id": r["bundle_id"], "qid": r["qid"], "tier": r["tier"], "regime": r["regime"], "method": m, "monotone": mono,
                        "pipeline_calls": o.calls, "brute_force_calls": 2 ** len(F), "n_fault_units": len(F), "n_clusters": len(groups), **s})
    return out


def calls_by(scores, method, tier, mono=None):
    return {s["qid"]: s["pipeline_calls"] for s in scores if s["method"] == method and s["tier"] == tier and (mono is None or s["monotone"] == mono)}


def report(scores):
    tiers = sorted({s["tier"] for s in scores})
    L = ["# PHASE 2 SEARCH (spec v1)", "", "Failed bundles only; clusters = fault units sharing a specialist slice; bootstrap = query-level, 10,000 resamples, 95% intervals.", ""]
    nm = defaultdict(lambda: [0, 0])
    for s in scores:
        if s["method"] == "levelwise":
            nm[s["tier"]][s["monotone"]] += 1
    L.append("Bundles by tier (non-monotone / monotone): " + "; ".join(f"{t}: {nm[t][0]}/{nm[t][1]}" for t in tiers) + "\n")
    for metric in METRICS:
        L += [f"## {metric} (all failed bundles)", "", "| method | " + " | ".join(tiers) + " |", "|---|" + "---|" * len(tiers)]
        for m in METHODS:
            L.append(f"| {m} | " + " | ".join(fmt(table(scores, m, t, metric)) for t in tiers) + " |")
        L.append("")
    L += ["## exact on monotone bundles only", "", "| method | " + " | ".join(tiers) + " |", "|---|" + "---|" * len(tiers)]
    for m in METHODS:
        row = []
        for t in tiers:
            by = {s["qid"]: s["exact"] for s in scores if s["method"] == m and s["tier"] == t and s["monotone"]}
            row.append(fmt(by))
        L.append(f"| {m} | " + " | ".join(row) + " |")
    L += ["", "## exact on NON-monotone bundles (diagnostic)", "", "| method | " + " | ".join(tiers) + " |", "|---|" + "---|" * len(tiers)]
    for m in METHODS:
        row = []
        for t in tiers:
            by = {s["qid"]: s["exact"] for s in scores if s["method"] == m and s["tier"] == t and not s["monotone"]}
            row.append(fmt(by) + f" n={len(by)}")
        L.append(f"| {m} | " + " | ".join(row) + " |")
    L += ["", "## pipeline calls per bundle (mean)", "", "| method | " + " | ".join(tiers) + " |", "|---|" + "---|" * len(tiers)]
    for m in METHODS:
        L.append(f"| {m} | " + " | ".join(f"{sum(c.values()) / len(c):.2f}" if (c := calls_by(scores, m, t)) else "n/a" for t in tiers) + " |")
    L.append("| brute_force | " + " | ".join(f"{sum(s['brute_force_calls'] for s in scores if s['method'] == 'levelwise' and s['tier'] == t) / max(1, sum(1 for s in scores if s['method'] == 'levelwise' and s['tier'] == t)):.2f}" for t in tiers) + " |")
    L += ["", "## Pre-registered checks (spec section 5)", ""]
    ok_all = True
    for t in ("D2", "D3"):
        if t not in tiers:
            continue
        by = {s["qid"]: s["exact"] for s in scores if s["method"] == "cluster_ddmin_enum" and s["tier"] == t and s["monotone"]}
        m, lo, hi = boot_ci(by) if by else (float("nan"),) * 3
        L.append(f"- H4 cluster_ddmin_enum exact on monotone {t} = {m:.2f} [{lo:.2f},{hi:.2f}] (need >= 0.90): **{'PASS' if m >= 0.90 else 'FAIL'}**")
        ok_all &= m >= 0.90
    if "D3" in tiers:
        d = paired_diff(table(scores, "cluster_ddmin_enum", "D3", "exact"), table(scores, "loo_restore", "D3", "exact"))
        m, lo, hi = boot_ci(d) if d else (float("nan"),) * 3
        L.append(f"- H4b exact(cluster_ddmin_enum) - exact(loo_restore) at D3 = {m:.2f} [{lo:.2f},{hi:.2f}] (need lower bound > 0): **{'PASS' if lo > 0 else 'FAIL'}**")
        c = calls_by(scores, "cluster_ddmin_enum", "D3")
        cm = sum(c.values()) / len(c)
        L.append(f"- H5a mean calls at D3 = {cm:.2f} (need <= 32 = half of brute force): **{'PASS' if cm <= 32 else 'FAIL'}**")
        for ref in ("shapley_b10", "levelwise"):
            d = paired_diff(calls_by(scores, "cluster_ddmin_enum", "D3"), calls_by(scores, ref, "D3"))
            m, lo, hi = boot_ci(d) if d else (float("nan"),) * 3
            L.append(f"- H5b calls(cluster_ddmin_enum) - calls({ref}) at D3 = {m:.2f} [{lo:.2f},{hi:.2f}] (need upper bound < 0): **{'PASS' if hi < 0 else 'FAIL'}**")
    pooled = {}
    for ref in ("ddmin_enum", "random_cluster_ddmin_enum"):
        d = {}
        for t in ("D2", "D3"):
            if t in tiers:
                d.update({f"{t}:{k}": v for k, v in paired_diff(calls_by(scores, "cluster_ddmin_enum", t), calls_by(scores, ref, t)).items()})
        m, lo, hi = boot_ci(d) if d else (float("nan"),) * 3
        L.append(f"- H6 calls(cluster_ddmin_enum) - calls({ref}), D2+D3 pooled = {m:.2f} [{lo:.2f},{hi:.2f}] (need upper bound < 0, else the cluster claim is dropped): **{'PASS' if hi < 0 else 'FAIL'}**")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--scale", default="stress")
    ap.add_argument("--shapley-b", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    slug = model_slug(resolve_model(a.model))
    enum_p = ROOT / "results" / "tables" / f"p0_enum_{slug}_{a.scale}.jsonl"
    bund_p = ROOT / "data" / "processed" / f"bundles_{slug}_{a.scale}.jsonl"
    if not enum_p.exists() or not bund_p.exists():
        print(f"[FAIL] missing {enum_p.name} or {bund_p.name}: run scripts\\run_phase0.py --scale {a.scale} first")
        return 2
    rows = [json.loads(l) for l in enum_p.read_text(encoding="utf-8").splitlines() if l.strip()]
    bundles = {b["bundle_id"]: b for b in (json.loads(l) for l in bund_p.read_text(encoding="utf-8").splitlines() if l.strip())}
    scores = run(rows, bundles, a.seed, a.shapley_b)
    tb = ROOT / "results" / "tables" / f"p2_search_{slug}_{a.scale}.jsonl"
    tb.write_text("\n".join(json.dumps(s, ensure_ascii=False) for s in scores) + "\n", encoding="utf-8")
    md = report(scores)
    rp = ROOT / "reports" / f"PHASE2_SEARCH_{slug}_{a.scale}.md"
    rp.write_text(md, encoding="utf-8")
    print(md)
    print(f"per-bundle scores -> {tb.relative_to(ROOT)}   report -> {rp.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
