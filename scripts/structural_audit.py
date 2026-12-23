#!/usr/bin/env python3
"""Structural-baseline audit (no model calls). For every C1 enumeration table in results/tables, how well do predictors that use ONLY the fault structure
(hop positions, no trajectory, no outcome) recover the exhaustive minimal-repair family? A benchmark that structure alone solves cannot rank diagnosers
(Naagarajan and Streif 2610.16661; Auditing Failure Attribution 2610.17747). Also reports the project's leave-one-out reference."""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_HOP = re.compile(r":h(\d+)$")


def hops(units: list[str]) -> list[int]:
    return sorted(int(_HOP.search(u).group(1)) for u in units)


def _fam(*sets):
    return sorted(sorted(s) for s in sets)


PREDICTORS = {
    "last_hop": lambda H: [[max(H)]],
    "first_hop": lambda H: [[min(H)]],
    "all_faults": lambda H: [sorted(H)],
    "all_singletons": lambda H: [[h] for h in H],
}


def audit(rows: list[dict]) -> dict:
    """rows: enumeration rows with status/minimal_sets/loo_success and fault_units named '<qid>:h<k>'. Only status=='failed' rows are scored."""
    agg = defaultdict(lambda: defaultdict(lambda: [0, 0]))     # config -> method -> [hit, n]
    for r in rows:
        if r.get("status") != "failed":
            continue
        H = hops(r["fault_units"])
        truth = sorted(sorted(hops(s)) for s in r["minimal_sets"])
        cfg = "+".join(map(str, H))
        for name, f in PREDICTORS.items():
            agg[cfg][name][1] += 1
            agg[cfg][name][0] += int(sorted(f(H)) == truth)
        agg[cfg]["leave_one_out (project)"][1] += 1
        agg[cfg]["leave_one_out (project)"][0] += int(bool(r.get("loo_success")))
        agg[cfg]["_n"][1] += 1
    out = {}
    for cfg, ms in agg.items():
        out[cfg] = {m: (h / n if n else 0.0, n) for m, (h, n) in ms.items() if m != "_n"}
    for name, keep in (("POOLED", lambda c: True), ("POOLED k>=2", lambda c: "+" in c)):     # k=1 cells are trivially solved by every predictor
        pooled = defaultdict(lambda: [0, 0])
        for cfg, ms in agg.items():
            if keep(cfg):
                for m, (h, n) in ms.items():
                    if m != "_n":
                        pooled[m][0] += h
                        pooled[m][1] += n
        out[name] = {m: (h / n if n else 0.0, n) for m, (h, n) in pooled.items()}
    return out


def render(name: str, res: dict) -> str:
    methods = list(res["POOLED"])
    k2 = res["POOLED k>=2"]
    L = [f"## {name}", "", "exact family match among FAILED bundles (structure-only predictors vs exhaustive truth)", "", "| config | n | " + " | ".join(methods) + " |", "|---|---|" + "---|" * len(methods)]
    for cfg, ms in res.items():
        n = next(iter(ms.values()))[1]
        L.append(f"| {cfg} | {n} | " + " | ".join(f"{ms[m][0]:.2f}" for m in methods) + " |")
    best = max((v[0], m) for m, v in k2.items() if m != "leave_one_out (project)")
    L += ["", f"best structure-only predictor pooled over k>=2 configs (n={k2[best[1]][1]}): **{best[1]} = {best[0]:.2f}**   (leave-one-out reference {k2['leave_one_out (project)'][0]:.2f})"]
    return "\n".join(L) + "\n"


def main() -> int:
    tabs = sorted((ROOT / "results" / "tables").glob("c1*_enum_*.jsonl"))
    if not tabs:
        print("no results/tables/c1*_enum_*.jsonl found")
        return 2
    md = ["# STRUCTURAL AUDIT (no model calls)", ""]
    for t in tabs:
        rows = [json.loads(l) for l in t.read_text(encoding="utf-8").splitlines() if l.strip()]
        md.append(render(t.name, audit(rows)))
    text = "\n".join(md)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "STRUCTURAL_AUDIT.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
