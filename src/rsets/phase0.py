"""Phase-0 metrics and the GO / NO-GO / FIX / INCONCLUSIVE decision, computed only from enumeration results and the build report."""
from __future__ import annotations

from collections import Counter

from rsets.stats import wilson


def _rate(k: int, n: int):
    return round(k / n, 4) if n else None


def tier_metrics(rows: list[dict]) -> dict:
    n = len(rows)
    base = [r for r in rows if r["status"] == "base_fail"]
    valid = [r for r in rows if r["status"] != "base_fail"]
    failed = [r for r in rows if r["status"] == "failed"]
    amb = [r for r in failed if r["regime"] != "unique_singleton"]
    return {"n": n, "base_fail": len(base), "valid": len(valid), "failed": len(failed), "absorbed": len(valid) - len(failed),
            "yield": _rate(len(failed), len(valid)), "yield_wilson95": [round(x, 4) for x in wilson(len(failed), len(valid))],
            "ambiguity": _rate(len(amb), len(failed)), "ambiguity_wilson95": [round(x, 4) for x in wilson(len(amb), len(failed))],
            "regimes": dict(Counter(r["regime"] for r in failed)),
            "loo_success": _rate(sum(r["loo_success"] for r in failed), len(failed)),
            "monotone_violation": _rate(sum(r["monotone_violation"] for r in failed), len(failed))}


def compute_metrics(rows: list[dict], build_report: dict, retest: dict, tiers: list[str]) -> dict:
    by = {t: tier_metrics([r for r in rows if r["tier"] == t]) for t in tiers}
    failed_all = [r for r in rows if r["status"] == "failed"]
    pa, pv = build_report.get("pairs_attempted", 0), build_report.get("pairs_valid", 0)
    return {"tiers": by, "base_fail_rate": _rate(sum(r["status"] == "base_fail" for r in rows), len(rows)),
            "monotone_violation_rate": _rate(sum(r["monotone_violation"] for r in failed_all), len(failed_all)),
            "paraphrase_valid_rate": _rate(pv, pa) if pa else None,
            "label_stability": _rate(retest.get("agree", 0), retest["n"]) if retest.get("n") else None, "retest_n": retest.get("n", 0),
            "leak_violations": build_report.get("leak_violations", 0)}


def decide(m: dict, g: dict, tiers: list[str]) -> dict:
    lo, hi = tiers[0], tiers[-1]
    T = m["tiers"]
    checks, fix, notes = {}, [], []

    def chk(name, value, ok, need):
        checks[name] = {"value": value, "need": need, "ok": bool(ok)}
        return ok

    if m["leak_violations"]:
        fix.append(f"{m['leak_violations']} leak violations in built bundles (must be 0)")
    if m["base_fail_rate"] is not None and not chk("base_fail_rate", m["base_fail_rate"], m["base_fail_rate"] <= g["base_fail_max"], f"<= {g['base_fail_max']}"):
        fix.append("too many bundles fail even when fully restored (clean-bundle accuracy too low)")
    if m["paraphrase_valid_rate"] is not None and not chk("paraphrase_valid_rate", m["paraphrase_valid_rate"], m["paraphrase_valid_rate"] >= g["paraphrase_valid_min"], f">= {g['paraphrase_valid_min']}"):
        fix.append("paraphrased copies are too often rejected (cannot build dependence tiers reliably)")
    if m["monotone_violation_rate"] is not None and not chk("monotone_violation_rate", m["monotone_violation_rate"], m["monotone_violation_rate"] <= g["monotonicity_violation_max"], f"<= {g['monotonicity_violation_max']}"):
        fix.append("restoring more evidence often breaks the answer (set semantics unreliable)")
    if m["retest_n"] < g["retest_min"]:
        notes.append(f"label stability not measurable: retest_n={m['retest_n']} < {g['retest_min']}")
        checks["label_stability"] = {"value": m["label_stability"], "need": f">= {g['label_stability_min']}", "ok": None}
    elif not chk("label_stability", m["label_stability"], m["label_stability"] >= g["label_stability_min"], f">= {g['label_stability_min']}"):
        fix.append("ground-truth labels are not reproducible across uncached reruns")
    y0 = T[lo]["yield"]
    if y0 is None or not chk(f"injection_yield_{lo}", y0, y0 >= g["injection_yield_min"], f">= {g['injection_yield_min']}"):
        fix.append("injected faults rarely break the pipeline (injection too weak or pipeline too robust)")
    if fix:
        return {"decision": "FIX", "reasons": fix, "notes": notes, "checks": checks}
    short = [t for t in tiers if T[t]["failed"] < g["min_failed_per_cell"]]
    for t in tiers:
        chk(f"failed_in_{t}", T[t]["failed"], T[t]["failed"] >= g["min_failed_per_cell"], f">= {g['min_failed_per_cell']}")
    if short:
        return {"decision": "INCONCLUSIVE", "reasons": [f"too few failed bundles in {short} (need {g['min_failed_per_cell']} each): run more queries"], "notes": notes, "checks": checks}
    a_hi, a_lo = T[hi]["ambiguity"], T[lo]["ambiguity"]
    drop = (T[lo]["loo_success"] or 0) - (T[hi]["loo_success"] or 0)
    ok1 = chk(f"ambiguity_{hi}", a_hi, a_hi >= g["ambiguity_high_min"], f">= {g['ambiguity_high_min']}")
    ok2 = chk(f"ambiguity_gap_{hi}_minus_{lo}", round(a_hi - a_lo, 4), a_hi - a_lo >= g["ambiguity_gap_min"], f">= {g['ambiguity_gap_min']}")
    ok3 = chk("single_fault_baseline_drop", round(drop, 4), drop >= g["baseline_drop_min"], f">= {g['baseline_drop_min']}")
    if ok1 and ok2 and ok3:
        return {"decision": "GO", "reasons": ["set-valued ambiguity appears under dependence and defeats the single-fault baseline"], "notes": notes, "checks": checks}
    why = [n for n, ok in (("ambiguity at high dependence is too low", ok1), ("ambiguity does not grow with dependence", ok2),
                           ("the single-fault baseline is not hurt by dependence", ok3)) if not ok]
    return {"decision": "NO-GO", "reasons": why, "notes": notes, "checks": checks}


def render_report(metrics: dict, decision: dict, build: dict, env: dict, tiers: list[str]) -> str:
    L = [f"# Phase 0 report ({env['model']}, scale {env['scale']})", "", f"## Decision: **{decision['decision']}**", ""]
    L += [f"- {r}" for r in decision["reasons"]] + [f"- note: {n}" for n in decision.get("notes", [])]
    L += ["", "## Per tier", "", "| tier | bundles | base-fail | valid | failed | absorbed | yield | ambiguity | LOO success | regimes |", "|---|---|---|---|---|---|---|---|---|---|"]
    for t in tiers:
        m = metrics["tiers"][t]
        L.append(f"| {t} | {m['n']} | {m['base_fail']} | {m['valid']} | {m['failed']} | {m['absorbed']} | {m['yield']} {m['yield_wilson95']} | "
                 f"{m['ambiguity']} {m['ambiguity_wilson95']} | {m['loo_success']} | {m['regimes']} |")
    L += ["", "## Gate checks", "", "| check | value | need | ok |", "|---|---|---|---|"]
    L += [f"| {k} | {v['value']} | {v['need']} | {v['ok']} |" for k, v in decision["checks"].items()]
    L += ["", "## Validity", "", f"- paraphrase validity: {metrics['paraphrase_valid_rate']}  (pairs {build.get('pairs_valid')}/{build.get('pairs_attempted')})",
          f"- label stability (uncached rerun): {metrics['label_stability']} on {metrics['retest_n']} bundles",
          f"- monotonicity violations among failed bundles: {metrics['monotone_violation_rate']}",
          f"- base-fail rate: {metrics['base_fail_rate']}", f"- leak violations: {metrics['leak_violations']}", "", "## Build funnel", ""]
    L += [f"- {k}: {v}" for k, v in build.get("funnel", {}).items()]
    L += ["", "## Environment", ""] + [f"- {k}: {v}" for k, v in env.items()]
    return "\n".join(L) + "\n"
