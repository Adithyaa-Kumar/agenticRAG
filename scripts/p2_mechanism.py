#!/usr/bin/env python3
"""Why is repair non-monotone? Reads the stored enumeration only (no model calls)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.mechanism import analyze_bundle, merge  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--model", default="primary"); ap.add_argument("--scale", default="stress"); a = ap.parse_args()
    slug = model_slug(resolve_model(a.model))
    rows = [json.loads(l) for l in (ROOT / "results" / "tables" / f"p0_enum_{slug}_{a.scale}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    bund = {b["bundle_id"]: b for b in (json.loads(l) for l in (ROOT / "data" / "processed" / f"bundles_{slug}_{a.scale}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}
    for tiers in (("D2",), ("D3",)):
        parts = [analyze_bundle(r, bund[r["bundle_id"]]) for r in rows if r["status"] == "failed" and r["tier"] in tiers]
        if not parts:
            continue
        m = merge(parts)
        print(f"\n=== {tiers[0]}  ({len(parts)} failed bundles) ===")
        print("answer of FAILING states whose proper subset repairs (violations):", dict(m["fail_kind_violation"]))
        print("answer of other failing states                                   :", dict(m["fail_kind_normal"]))
        print("correct rate by number of restored units k:", {k: f"{v[0]}/{v[1]}={v[0] / v[1]:.2f}" for k, v in sorted(m["by_k"].items())})
        print("single-unit additions to a REPAIRING state that break it (by added-unit type):")
        for k in sorted(m["step_total"]):
            n, b = m["step_total"][k], m["step_break"][k]
            print(f"   {k[0]:6} {k[1]:24} {k[2]:12} {b}/{n} = {b / n:.2f}")
        tot, brk = sum(m["step_total"].values()), sum(m["step_break"].values())
        print(f"   ALL additions: {brk}/{tot} = {brk / max(1, tot):.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
