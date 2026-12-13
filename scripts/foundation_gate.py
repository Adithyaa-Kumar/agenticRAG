#!/usr/bin/env python3
"""One-command foundation gate: reads the artifacts of P0.1-P0.3 and reports PASS / FAIL / PENDING per check."""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import resolve_model  # noqa: E402
from rsets.foundation import overall, run_checks  # noqa: E402


def main() -> int:
    cfg = yaml.safe_load((ROOT / "configs" / "gates" / "foundation.yaml").read_text())
    checks = run_checks(ROOT, cfg, resolve_model("primary"))
    for c in checks:
        print(f"[{c.status:<7}] {c.name:<24} {c.detail}")
    res = overall(checks)
    print(f"\nFOUNDATION GATE: {res}")
    return 0 if res == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
