#!/usr/bin/env python3
"""Compare candidate models with the pre-declared selection rule and write reports/model_choice.json."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.selection import choose, summarize  # noqa: E402

COLS = ["foundation_gate", "pipeline_accuracy", "pipeline_dependent_frac", "repeat_answer_agreement", "finding_agreement",
        "seconds_per_pipeline_run", "gpu_resident_fraction", "acc_with_evidence", "acc_closed_book", "evidence_dependent_n"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["primary", "replication"])
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "configs" / "gates" / "model_selection.yaml").read_text())
    found = yaml.safe_load((ROOT / "configs" / "gates" / "foundation.yaml").read_text())
    tags = {m: resolve_model(m) for m in a.models}
    sums = [dict(summarize(ROOT, found, model_slug(t)), tag=t) for t in tags.values()]
    w = max(len(c) for c in COLS)
    print(f"{'':<{w}}  " + "  ".join(f"{s['tag']:<16}" for s in sums))
    for c in COLS:
        print(f"{c:<{w}}  " + "  ".join(f"{str(s.get(c, '-')):<16}" for s in sums))
    best, reasons = choose(sums, cfg)
    for s in sums:
        if reasons[s["slug"]]:
            print(f"not eligible: {s['tag']}: " + "; ".join(reasons[s["slug"]]))
    print(f"\nSELECTED MODEL: {best['tag'] if best else 'none (no eligible model yet)'}")
    out = ROOT / "reports" / "model_choice.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"rule": cfg, "candidates": sums, "not_eligible": reasons, "selected": best["tag"] if best else None}, indent=2))
    print(f"-> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
