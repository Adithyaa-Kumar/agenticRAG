#!/usr/bin/env python3
"""Phase 1 baselines scored against exhaustive minimal-repair-set ground truth (docs/PHASE1_SPEC.md v1).
Methods run as lookups into the stored enumeration (results/tables/p0_enum_<slug>_<scale>.jsonl); no pipeline calls are made.
Only --judge calls the model (one cached call per failed bundle)."""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.baselines import (Oracle, exact_shapley, judge_messages, loo_restore, parse_judge, predict_all, random_single,  # noqa: E402
                             shapley_sampled, table_from_outcomes)
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.p1_metrics import boot_ci, paired_diff, score  # noqa: E402

METHODS = ["loo_restore", "shapley_b10", "llm_judge", "predict_all", "random_single"]
TIERS = ["D0", "D1", "D2"]      # overwritten in main() from the enumeration so stress scales report D3
METRICS = ["exact", "f1", "unit_f1", "valid", "min_card_hit"]


def load_template(path: Path) -> dict:
    t = path.read_text(encoding="utf-8")
    sys_part, user_part = t.split("---USER---")
    return {"system": sys_part.replace("---SYSTEM---", "").strip(), "user": user_part.strip()}


def run(rows, bundles, judge_fn, seed, B):
    out = []
    for r in rows:
        if r["status"] != "failed":
            continue
        F = r["fault_units"]
        table = table_from_outcomes(r["outcomes"])
        M = frozenset(frozenset(s) for s in r["minimal_sets"])
        okf = lambda S, t=table: t[frozenset(S)]          # uncounted lookup used only for scoring
        fams, calls, extra = {}, {}, {}
        o = Oracle(F, table); fams["loo_restore"] = loo_restore(F, o); calls["loo_restore"] = o.calls
        o = Oracle(F, table); phi, fams["shapley_b10"] = shapley_sampled(F, o, r["bundle_id"], B, seed); calls["shapley_b10"] = o.calls
        extra["shapley_phi"] = phi
        o = Oracle(F, table); fams["predict_all"] = predict_all(F, o); calls["predict_all"] = o.calls
        o = Oracle(F, table); fams["random_single"] = random_single(F, o, r["bundle_id"], seed); calls["random_single"] = o.calls
        if judge_fn is not None:
            fams["llm_judge"] = judge_fn(r, bundles[r["bundle_id"]]); calls["llm_judge"] = 0
        for m, P in fams.items():
            s = score(P, M, F, okf, r["regime"])
            out.append({"bundle_id": r["bundle_id"], "qid": r["qid"], "tier": r["tier"], "regime": r["regime"], "method": m,
                        "pipeline_calls": calls[m], "brute_force_calls": 2 ** len(F), "n_fault_units": len(F),
                        "family": sorted(sorted(S) for S in P), "truth": sorted(sorted(S) for S in M), **s})
    return out


def table(scores, method, tier, metric):
    by = {s["qid"]: s[metric] for s in scores if s["method"] == method and s["tier"] == tier and s[metric] is not None}
    return by


def fmt(by):
    if not by:
        return "n/a"
    m, lo, hi = boot_ci(by)
    return f"{m:.2f} [{lo:.2f},{hi:.2f}]"


def report(scores, rows, retest, judge_on):
    L = ["# PHASE 1 BASELINES (spec v1)", "", "Scored on bundles with status `failed`; bootstrap = query-level, 10,000 resamples, 95% percentile intervals.", ""]
    cnt = defaultdict(lambda: defaultdict(int))
    for r in rows:
        cnt[r["tier"]][r["status"]] += 1
    L.append("Status counts: " + "; ".join(f"{t}: " + ", ".join(f"{k}={v}" for k, v in sorted(cnt[t].items())) for t in TIERS))
    L.append("")
    methods = [m for m in METHODS if any(s["method"] == m for s in scores)]
    for metric in METRICS:
        L += [f"## {metric}", "", "| method | " + " | ".join(TIERS) + " |", "|---|" + "---|" * len(TIERS)]
        for m in methods:
            L.append(f"| {m} | " + " | ".join(fmt(table(scores, m, t, metric)) for t in TIERS) + " |")
        L.append("")
    L += ["## pipeline calls per bundle (mean) vs brute force over fault units", "", "| method | " + " | ".join(TIERS) + " |", "|---|" + "---|" * len(TIERS)]
    for m in methods + ["brute_force"]:
        cells = []
        for t in TIERS:
            xs = [s["brute_force_calls" if m == "brute_force" else "pipeline_calls"] for s in scores if s["tier"] == t and (m == "brute_force" or s["method"] == m)]
            cells.append(f"{sum(xs) / len(xs):.2f}" if xs else "n/a")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    L.append("")
    L += ["## exact match by regime (dependent tiers pooled)", "", "| method | unique_singleton | unique_joint | multiple |", "|---|---|---|---|"]
    for m in methods:
        cells = []
        for reg in ["unique_singleton", "unique_joint", "multiple"]:
            v = [s["exact"] for s in scores if s["method"] == m and s["regime"] == reg and s["tier"] not in ("D0",)]
            cells.append(f"{sum(v) / len(v):.2f} (n={len(v)})" if v else "n/a")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    L.append("")

    # ---- pre-registered checks
    L += ["## Pre-registered checks (spec section 6)", ""]
    e0, e2 = table(scores, "loo_restore", "D0", "exact"), table(scores, "loo_restore", "D2", "exact")
    d = paired_diff(e0, e2)
    dm, dlo, dhi = boot_ci(d) if d else (float("nan"),) * 3
    h1 = bool(d) and dm >= 0.30 and dlo > 0
    L.append(f"- H1 LOO exact D0 - D2 = {dm:.2f} [{dlo:.2f},{dhi:.2f}] (need >= 0.30, lower bound > 0): **{'PASS' if h1 else 'FAIL'}**")
    non_loo = [m for m in ("shapley_b10", "llm_judge") if m in methods]
    d2 = {m: (boot_ci(table(scores, m, "D2", "exact"))[0] if table(scores, m, "D2", "exact") else float("nan")) for m in non_loo}
    h2 = any(v < 0.50 for v in d2.values())
    easy = any(v >= 0.90 for v in d2.values())
    L.append(f"- H2 D2 exact of non-LOO baselines: {', '.join(f'{m}={v:.2f}' for m, v in d2.items())} (need one < 0.50; none >= 0.90): "
             f"**{'PASS' if h2 and not easy else 'FAIL'}**" + ("" if judge_on else "  (LLM judge not run: H2 rests on Shapley only)"))
    mx = max((s["brute_force_calls"] for s in scores), default=0)
    L.append(f"- H3 max brute-force cost over fault units = {mx} calls (need >= 16 for an efficiency claim): **{'PASS' if mx >= 16 else 'NOT YET (needs the D3 tier)'}**")
    cells_ok = all(sum(1 for r in rows if r["tier"] == t and r["status"] == "failed") >= 20 for t in TIERS)
    L.append(f"- cells >= 20 failed bundles per tier: **{'PASS' if cells_ok else 'FAIL'}**")
    n_rt = retest.get("n_requested") or retest.get("n") or 0
    stab = retest.get("agree_frac") if retest.get("agree_frac") is not None else (retest.get("agree", 0) / n_rt if n_rt else None)
    L.append(f"- label stability >= 0.85 on >= 40 bundles: stability={stab} on n={n_rt}: **{'PASS' if (stab is not None and stab >= 0.85 and n_rt >= 40) else 'NOT MET'}**")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--scale", default="pilot")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--judge", action="store_true", help="also run the LLM judge (one cached model call per failed bundle)")
    ap.add_argument("--shapley-b", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    tag = resolve_model(a.model)
    slug = model_slug(tag)
    enum_p = ROOT / "results" / "tables" / f"p0_enum_{slug}_{a.scale}.jsonl"
    bund_p = ROOT / "data" / "processed" / f"bundles_{slug}_{a.scale}.jsonl"
    if not enum_p.exists() or not bund_p.exists():
        print(f"[FAIL] missing {enum_p.name} or {bund_p.name}: run scripts\\run_phase0.py first")
        return 2
    rows = [json.loads(l) for l in enum_p.read_text(encoding="utf-8").splitlines() if l.strip()]
    TIERS[:] = sorted({r["tier"] for r in rows})
    bundles = {b["bundle_id"]: b for b in (json.loads(l) for l in bund_p.read_text(encoding="utf-8").splitlines() if l.strip())}
    judge_fn = None
    if a.judge:
        from rsets.llm import CachedLLM, OllamaLLM
        inner = OllamaLLM(tag, host=a.host, options={"num_ctx": 4096})
        if not inner.has_model():
            print(f"[FAIL] Ollama/model not available: ollama pull {tag}")
            return 2
        llm = CachedLLM(inner, ROOT / "results" / "cache")
        tpl = load_template(ROOT / "configs" / "judge_prompt.txt")

        def judge_fn(r, b):
            msgs, idmap = judge_messages(tpl, b, r["outcomes"][""]["answer"], a.seed)
            return parse_judge(llm.chat(msgs, max_tokens=40).text, idmap)
    scores = run(rows, bundles, judge_fn, a.seed, a.shapley_b)
    rt_p = ROOT / "results" / "tables" / f"p0_retest_{slug}_{a.scale}.json"
    retest = json.loads(rt_p.read_text(encoding="utf-8")) if rt_p.exists() else {}
    tb = ROOT / "results" / "tables" / f"p1_baselines_{slug}_{a.scale}.jsonl"
    tb.write_text("\n".join(json.dumps(s, ensure_ascii=False) for s in scores) + "\n", encoding="utf-8")
    md = report(scores, rows, retest, a.judge)
    rp = ROOT / "reports" / f"PHASE1_BASELINES_{slug}_{a.scale}.md"
    rp.parent.mkdir(exist_ok=True)
    rp.write_text(md, encoding="utf-8")
    print(md)
    print(f"per-bundle scores -> {tb.relative_to(ROOT)}   report -> {rp.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
