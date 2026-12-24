#!/usr/bin/env python3
"""Stage E1 (docs/STAGE_E_SPEC.md): offline analysis of the Stage D exhaustive tables. No model calls; runs in about a minute.
python scripts\\stage_e_offline.py            (reads results\\tables\\stage_d_enum_qwen2.5_7b__fresh.jsonl, writes reports\\STAGE_E1_*.md and results\\tables\\stage_e1_cases_*.jsonl)"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.baselines import loo_restore, shapley_sampled  # noqa: E402
from rsets.noise import table as outcome_table  # noqa: E402
from rsets.redundancy import _copies, baselines as floors  # noqa: E402
from rsets.search import ddmin_enum, is_monotone, loo_pairs  # noqa: E402
from rsets.stage_e import (ProbeOracle, auc, border_lower_bound, boot_ci, cidx, curve, gcjr, key_index, key_read, key_reverse,  # noqa: E402
                           levelwise_ord, mono_adaptive)

FLOORS = ["all_copies", "first_copy", "last_copy", "all_singletons", "read_set"]


def fam_copies(fam) -> list:
    return sorted(_copies(list(S)) for S in fam)


def load(path: Path) -> list[dict]:
    recs = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for r in recs:                                             # JSON turns int keys into strings
        r["copy_idx"] = {int(k): v for k, v in r["copy_idx"].items()}
    return recs


def run_bundle(row: dict, copy_idx: dict) -> dict:
    """All methods on one failed bundle. Returns per-method {exact, probes, curve?} plus structural facts."""
    F = sorted(row["fault_units"], key=cidx)
    t = outcome_table(row["outcomes"])
    truth = frozenset(frozenset(s) for s in row["minimal_sets"])
    tc = fam_copies(truth)
    read_units = {u for u in F if copy_idx[cidx(u)] in set(row["outcomes"][""]["read"])}
    X = 2 ** len(F) - 2
    out: dict = {"qid": row["qid"], "k": len(F), "X": X, "regime": row["regime"], "monotone": is_monotone(t), "truth": tc, "read": sorted(cidx(u) for u in read_units)}

    def rec(name, fam, o, with_curve=False):
        d = {"exact": int(fam == truth), "probes": o.calls}
        if with_curve:
            d["curve"] = curve(o, truth, X)
        out[name] = d

    fl = floors(row, copy_idx)
    for m in FLOORS:
        out[m] = {"exact": int(sorted(fl[m]) == tc), "probes": 0}
    o = ProbeOracle(F, t); rec("loo_restore", loo_restore(F, o), o)
    o = ProbeOracle(F, t); _, fam = shapley_sampled(F, o, row["bundle_id"], B=10); rec("shapley_b10", fam, o)
    for name, key in (("lv_index", key_index), ("lv_reverse", key_reverse), ("lv_read", key_read(read_units))):
        o = ProbeOracle(F, t); rec(name, levelwise_ord(F, o, key), o, True)
    o = ProbeOracle(F, t); rec("gcjr_all", gcjr(F, o), o)
    o2 = ProbeOracle(F, t); out["gcjr_equals_loo_pairs"] = int(loo_pairs(F, o2) == gcjr(F, ProbeOracle(F, t)) and o2.calls == out["gcjr_all"]["probes"])
    o = ProbeOracle(F, t); rec("gcjr_slice", gcjr(F, o, domain=sorted(read_units, key=cidx)), o)
    o = ProbeOracle(F, t); rec("ddmin_enum", ddmin_enum(F, o), o)
    for name, key in (("mono_index", key_index), ("mono_read", key_read(read_units))):
        o = ProbeOracle(F, t); rec(name, mono_adaptive(F, o, key), o, True)
    B = border_lower_bound(F, t)
    out["border_lb"] = X if B is None else B
    # structural facts for E1c
    sizes = [len(s) for s in truth]
    out["has_size3"] = int(max(sizes) >= 3) if sizes else 0
    out["slice_covers"] = int(all(len(s) <= 2 and {u for u in s} <= read_units for s in truth))
    out["unread_in_truth"] = int(any(not ({u for u in s} <= read_units) for s in truth))
    return out


def cell_stats(cases: list[dict], methods: list[str]) -> dict:
    res = {}
    for m in methods:
        res[m] = {"exact": boot_ci([c[m]["exact"] for c in cases]), "probes": sum(c[m]["probes"] for c in cases) / len(cases)}
    return res


def paired_auc(cases: list[dict], a: str, b: str) -> tuple:
    return boot_ci([auc(c[a]["curve"]) - auc(c[b]["curve"]) for c in cases], seed=1)


def fmt_ci(t) -> str:
    return f"{t[0]:.2f} [{t[1]:.2f},{t[2]:.2f}]"


def render(cells: dict, gates: dict, decision: str, meta: dict) -> str:
    L = ["# STAGE E1 REPORT (offline, Stage D tables; spec docs/STAGE_E_SPEC.md)", "",
         f"source {meta['src']} | questions {meta['n_q']} | single model, single dataset, agent v1, LLM-made mirrors (disclosed) | replay residual 0.5%", ""]
    methods = FLOORS + ["loo_restore", "shapley_b10", "lv_index", "lv_reverse", "lv_read", "gcjr_all", "gcjr_slice", "ddmin_enum", "mono_index", "mono_read"]
    for k in sorted(cells, key=int, reverse=True):
        c = cells[k]
        cs = c["stats"]
        L += [f"## k={k} copies corruptible ({'PRIMARY' if k == meta['primary'] else 'other'}): failed bundles n={c['n']}, unknown states X={c['X']}, regimes {c['regimes']}", "",
              "| method | exact family [95% CI] | mean probes |", "|---|---|---|"]
        L += [f"| {m} | {fmt_ci(cs[m]['exact'])} | {cs[m]['probes']:.2f} |" for m in methods]
        L += [f"| border lower bound (monotone) | - | {c['border_mean']:.2f} |", "",
              f"monotone tables {c['n_mono']}/{c['n']}; E1a headroom (X-B)/X = {fmt_ci(c['headroom'])}; size-3 minimal sets in {c['size3']:.2f} of bundles (GCJR q<=2 cannot return them); "
              f"read-set-slice covers the true family in {fmt_ci(c['slice'])}; true family includes a copy that was NOT read in the all-corrupt run in {c['unread']:.2f}",
              f"AUC of the budget curve (mean exact accuracy over b=1..{max(c['X'] - 1, 1)}): index {c['auc_index']:.3f}, reverse {c['auc_reverse']:.3f}, read {c['auc_read']:.3f}; "
              f"paired read-index {fmt_ci(c['d_read_index'])}; monotone-adaptive read-index {fmt_ci(c['d_mono'])}", ""]
    L += ["## gates", ""] + [f"- {g}: {('SUPPORTED' if v[0] else 'NOT SUPPORTED') if g.startswith('E1c') else ('PASS' if v[0] else 'FAIL')}  ({v[1]})" for g, v in gates.items()] + ["", f"**DECISION: {decision}**", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "results" / "tables" / "stage_d_enum_qwen2.5_7b__fresh.jsonl"))
    ap.add_argument("--primary", default="3", help="the k whose failed bundles carry gates E1a-E1c (default 3 = the pre-registered cell)")
    a = ap.parse_args()
    src = Path(a.src)
    recs = load(src)
    by_k = defaultdict(list)
    for r in recs:
        for k, row in r["rows"].items():
            if row["status"] == "failed" and int(k) >= 2:
                by_k[k].append(run_bundle(row, r["copy_idx"]))
    cells = {}
    all_methods = FLOORS + ["loo_restore", "shapley_b10", "lv_index", "lv_reverse", "lv_read", "gcjr_all", "gcjr_slice", "ddmin_enum", "mono_index", "mono_read"]
    for k, cs in by_k.items():
        n, X = len(cs), cs[0]["X"]
        assert all(c["lv_index"]["probes"] == c["lv_read"]["probes"] == c["lv_reverse"]["probes"] for c in cs), "levelwise probe totals must not depend on order"
        assert all(c["gcjr_equals_loo_pairs"] for c in cs), "GCJR-(all) must coincide with loo_pairs on parallel copies"
        cells[k] = {
            "n": n, "X": X, "regimes": dict(Counter(c["regime"] for c in cs)),
            "stats": cell_stats(cs, all_methods), "border_mean": sum(c["border_lb"] for c in cs) / n, "n_mono": sum(c["monotone"] for c in cs),
            "headroom": boot_ci([(c["X"] - c["border_lb"]) / c["X"] for c in cs], seed=2), "size3": sum(c["has_size3"] for c in cs) / n,
            "slice": boot_ci([c["slice_covers"] for c in cs], seed=3), "unread": sum(c["unread_in_truth"] for c in cs) / n,
            "auc_index": sum(auc(c["lv_index"]["curve"]) for c in cs) / n, "auc_reverse": sum(auc(c["lv_reverse"]["curve"]) for c in cs) / n, "auc_read": sum(auc(c["lv_read"]["curve"]) for c in cs) / n,
            "d_read_index": paired_auc(cs, "lv_read", "lv_index"), "d_mono": paired_auc(cs, "mono_read", "mono_index"), "cases": cs}
    p = cells.get(a.primary)
    if not p:
        print(f"[FAIL] no failed k={a.primary} bundles")
        return 1
    s = cells.get("2")
    d3, d2 = p["d_read_index"], (s["d_read_index"] if s else (0.0, 0.0, 0.0))
    gates = {
        "E1a_headroom (mean (X-B)/X >= 0.25 on failed k=3)": (p["headroom"][0] >= 0.25, f"{p['headroom'][0]:.2f}"),
        "E1b_LOO_collapse (LOO exact <= 0.60 on failed k=3)": (p["stats"]["loo_restore"]["exact"][0] <= 0.60, f"{p['stats']['loo_restore']['exact'][0]:.2f}"),
        "E1c_slice_coverage (prediction < 0.80; reported either way)": (p["slice"][0] < 0.80, f"{p['slice'][0]:.2f}"),
        "E1d_read_guided (AUC CI excludes 0, positive, at k=3 AND k=2)": (d3[1] > 0 and d2[1] > 0, f"k3 {fmt_ci(d3)}; k2 {fmt_ci(d2)}"),
    }
    a_, d_ = gates["E1a_headroom (mean (X-B)/X >= 0.25 on failed k=3)"][0], gates["E1d_read_guided (AUC CI excludes 0, positive, at k=3 AND k=2)"][0]
    decision = ("E1-PASS: probe frontier testable and read-guided policy helps -> E2 optional robustness" if a_ and d_ else
                "E1-HEADROOM-FAIL: probe-frontier claim untestable at k=3 -> run E2 (k=4) before any RQ3 claim" if not a_ else
                "E1-METHOD-FAIL: headroom exists but read-guided ordering does not help -> no method claim; measurement contribution (RQ1, RQ2, E1b, E1c)")
    slug = src.stem.replace("stage_d_enum_", "")
    md = render(cells, gates, decision, {"src": str(src.relative_to(ROOT)) if src.is_relative_to(ROOT) else str(src), "n_q": len(recs), "primary": a.primary})
    rp = ROOT / "reports" / f"STAGE_E1_{slug}.md"
    rp.parent.mkdir(exist_ok=True)
    rp.write_text(md, encoding="utf-8")
    tb = ROOT / "results" / "tables" / f"stage_e1_cases_{slug}.jsonl"
    tb.write_text("\n".join(json.dumps({"k": k, **c}) for k, v in cells.items() for c in v["cases"]) + "\n", encoding="utf-8")
    print(md + f"-> {rp.relative_to(ROOT)}  {tb.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
