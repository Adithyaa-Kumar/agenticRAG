#!/usr/bin/env python3
"""Foundation gate for one model: reads the artifacts of P0.1-P0.3 and reports PASS / FAIL / PENDING per check."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.foundation import overall, run_checks  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "configs" / "gates" / "foundation.yaml").read_text())
    tag = resolve_model(a.model)
    checks = run_checks(ROOT, cfg, model_slug(tag))
    print(f"foundation gate for {tag}")
    for c in checks:
        print(f"[{c.status:<7}] {c.name:<24} {c.detail}")
    res = overall(checks)
    print(f"\nFOUNDATION GATE ({tag}): {res}")
    return 0 if res == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
