#!/usr/bin/env python3
"""One command for Phase 0: foundation gate check -> build bundles -> enumerate repair sets -> GO / NO-GO.
Phase 1 is the same command with --scale full (more queries; baselines are added on top of these bundles)."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "scripts"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--scale", default="pilot")
    ap.add_argument("--raw-dir", default=None)
    ap.add_argument("--n-queries", type=int, default=0)
    ap.add_argument("--force-build", action="store_true", help="rebuild bundles even if they exist")
    ap.add_argument("--skip-foundation-check", action="store_true")
    a = ap.parse_args()
    common = ["--model", a.model, "--host", a.host, "--scale", a.scale]
    if not a.skip_foundation_check:
        print("=== foundation gate ===", flush=True)
        if subprocess.run([sys.executable, str(S / "foundation_gate.py"), "--model", a.model]).returncode != 0:
            print(f"\nBLOCKED: run  python scripts\\run_foundation.py --model {a.model}  until the gate passes, then rerun this command.")
            return 2
    bundles = ROOT / "data" / "processed"
    build_cmd = [str(S / "p0_build_bundles.py")] + common + (["--raw-dir", a.raw_dir] if a.raw_dir else []) + (["--n-queries", str(a.n_queries)] if a.n_queries else [])
    from_slug = None
    sys.path.insert(0, str(ROOT / "src"))
    from rsets.config import model_slug, resolve_model
    slug = model_slug(resolve_model(a.model))
    if a.force_build or not (bundles / f"bundles_{slug}_{a.scale}.jsonl").exists():
        print("\n=== build bundles ===", flush=True)
        rc = subprocess.run([sys.executable] + build_cmd).returncode
        if rc != 0:
            print(f"\nSTOPPED: bundle building failed (exit {rc})")
            return rc
    else:
        print("\n[skip] bundles exist (use --force-build to rebuild)")
    print("\n=== enumerate repair sets and decide ===", flush=True)
    return subprocess.run([sys.executable, str(S / "p0_run.py")] + common + (["--skip-foundation-check"] if a.skip_foundation_check else [])).returncode


if __name__ == "__main__":
    sys.exit(main())
