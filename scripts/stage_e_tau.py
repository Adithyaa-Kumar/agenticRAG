#!/usr/bin/env python3
"""Stage E-tau (docs/PUBLICATION_PLAN.md, step P0): which AGGREGATION RULE does the agent apply to redundant corrupted/clean copies? Offline, no model calls, seconds.
For every failed Stage D bundle: tau = size of the smallest repairing set of restored copies; singletons = copies that repair alone; class
  any_clean        every single copy repairs                (symmetric OR: one clean copy is enough)
  some_singletons  tau = 1 but only some copies repair      (position/identity dependent)
  joint            tau >= 2                                 (a clean minority is not enough; the corrupted copies overdetermine the failure)
Also: is the whole table a symmetric count-threshold function, and how exact is leave-one-out inside each class.
python scripts\\stage_e_tau.py"""
from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from rsets.noise import table as outcome_table  # noqa: E402
from rsets.stage_e import boot_ci, cidx  # noqa: E402
from stage_e_offline import fmt_ci, load  # noqa: E402


def classify(row: dict, copy_idx: dict) -> dict:
    F = sorted(row["fault_units"], key=cidx)
    t = outcome_table(row["outcomes"])
    minimal = frozenset(frozenset(s) for s in row["minimal_sets"])
    tau = min(len(s) for s in minimal)
    sing = [cidx(u) for u in F if t[frozenset([u])]]
    read_paras = set(row["outcomes"][""]["read"])
    read = [cidx(u) for u in F if copy_idx[cidx(u)] in read_paras]
    cls = "joint" if tau >= 2 else ("any_clean" if len(sing) == len(F) else "some_singletons")
    loo = frozenset(frozenset([u]) for u in F if t[frozenset([u])])
    return {"k": len(F), "tau": tau, "singletons": sing, "read": read, "cls": cls, "n_min": len(minimal),
            "symmetric": int(all(t[S] == (len(S) >= tau) for S in t)), "loo_exact": int(loo == minimal)}


def render(cells: dict, src: str, n_q: int) -> str:
    L = ["# STAGE E-TAU REPORT (offline; aggregation rule of the agent over redundant copies)", "",
         f"source {src} | questions {n_q} | single model, single dataset, agent v1, hop-3 copies, LLM-made mirrors (disclosed) | descriptive, no gate", ""]
    for k in sorted(cells, reverse=True):
        cs = cells[k]
        n = len(cs)
        L += [f"## k={k}: failed bundles n={n}", "", f"tau distribution (smallest repairing set size): {dict(sorted(Counter(c['tau'] for c in cs).items()))}",
              f"number of minimal sets: {dict(sorted(Counter(c['n_min'] for c in cs).items()))}", "", "| class | share [95% CI] | LOO exact within class |", "|---|---|---|"]
        for cl in ("any_clean", "some_singletons", "joint"):
            sub = [c for c in cs if c["cls"] == cl]
            loo = f"{sum(c['loo_exact'] for c in sub)}/{len(sub)}" if sub else "-"
            L.append(f"| {cl} | {fmt_ci(boot_ci([int(c['cls'] == cl) for c in cs], seed=4))} | {loo} |")
        L += ["", f"whole table is a symmetric count-threshold function: {fmt_ci(boot_ci([c['symmetric'] for c in cs], seed=5))}"]
        per = defaultdict(lambda: [0, 0])
        for c in cs:
            for j in range(k):
                per[j][1] += 1
                per[j][0] += int(j in c["singletons"])
        L += ["", "share of bundles in which copy j repairs alone (j=0 original paragraph, j>=1 mirrors): " + ", ".join(f"c{j} {per[j][0] / per[j][1]:.2f}" for j in sorted(per)),
              f"H2 paired difference (c0 repairs alone) - (c{k - 1} repairs alone): {fmt_ci(boot_ci([int(0 in c['singletons']) - int(k - 1 in c['singletons']) for c in cs], seed=6))}",
              f"H1 share of failed bundles with tau >= 2: {fmt_ci(boot_ci([int(c['tau'] >= 2) for c in cs], seed=7))}"]
        rd = [(j in c["singletons"], j in c["read"]) for c in cs for j in range(k)]
        r1 = [s for s, r in rd if r]
        r0 = [s for s, r in rd if not r]
        L += [f"P(copy repairs alone | it was read in the all-corrupt run) = {sum(r1) / len(r1):.2f} (n={len(r1)}); | not read = {(sum(r0) / len(r0)) if r0 else float('nan'):.2f} (n={len(r0)})",
              f"copies read in the all-corrupt run: {dict(sorted(Counter(len(c['read']) for c in cs).items()))}", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "results" / "tables" / "stage_d_enum_qwen2.5_7b__fresh.jsonl"))
    a = ap.parse_args()
    src = Path(a.src)
    recs = load(src)
    cells = defaultdict(list)
    for r in recs:
        for k, row in r["rows"].items():
            if row["status"] == "failed" and int(k) >= 2:
                cells[int(k)].append(classify(row, r["copy_idx"]))
    if not cells:
        print("[FAIL] no failed k>=2 bundles")
        return 1
    md = render(cells, src.name, len(recs))
    rp = ROOT / "reports" / f"STAGE_E_TAU_{src.stem.replace('stage_d_enum_', '')}.md"
    rp.parent.mkdir(exist_ok=True)
    rp.write_text(md, encoding="utf-8")
    print(md + f"-> {rp.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
