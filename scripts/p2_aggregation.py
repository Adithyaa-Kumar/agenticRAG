#!/usr/bin/env python3
"""Does a simple parameter-free aggregation rule explain the stored repair behaviour? Stored enumeration only (no model calls).
Per rule and tier: state-level accuracy against the observed correctness, and the share of bundles whose predicted minimal-repair FAMILY equals the observed one."""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.aggregation import make_rules, minimal_family, predicted_table  # noqa: E402
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.noise import table  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--model", default="primary"); ap.add_argument("--scale", default="stress"); a = ap.parse_args()
    slug = model_slug(resolve_model(a.model))
    rows = [json.loads(l) for l in (ROOT / "results" / "tables" / f"p0_enum_{slug}_{a.scale}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    bund = {b["bundle_id"]: b for b in (json.loads(l) for l in (ROOT / "data" / "processed" / f"bundles_{slug}_{a.scale}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}
    acc, fam, nb, base = defaultdict(lambda: defaultdict(lambda: [0, 0])), defaultdict(lambda: defaultdict(lambda: [0, 0])), defaultdict(int), defaultdict(lambda: [0, 0])
    for r in rows:
        if r["status"] != "failed" or r["tier"] == "D0":
            continue
        t = table(r["outcomes"])
        M = minimal_family(t)
        nb[r["tier"]] += 1
        base[r["tier"]][0] += max(sum(t.values()), len(t) - sum(t.values()))
        base[r["tier"]][1] += len(t)
        for name, rule in make_rules(r["fault_units"], bund[r["bundle_id"]]).items():
            p = predicted_table(rule, r["fault_units"])
            acc[r["tier"]][name][0] += sum(p[S] == t[S] for S in t)
            acc[r["tier"]][name][1] += len(t)
            fam[r["tier"]][name][0] += int(minimal_family(p) == M)
            fam[r["tier"]][name][1] += 1
    print("rule                      " + "  ".join(f"{t}: state-acc / family-exact" for t in sorted(acc)))
    names = list(next(iter(acc.values())).keys())
    for n in names:
        print(f"{n:25} " + "  ".join(f"{acc[t][n][0] / acc[t][n][1]:.3f} / {fam[t][n][0] / fam[t][n][1]:.2f}  (n={nb[t]})        " for t in sorted(acc)))
    print("majority-class state accuracy: " + ", ".join(f"{t}: {base[t][0] / base[t][1]:.3f}" for t in sorted(base)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
