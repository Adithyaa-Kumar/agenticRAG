#!/usr/bin/env python3
"""One command for the whole foundation of one model: clean accuracy -> scorer review -> pipeline -> repeatability -> gate.

Resumable and staleness-aware: a stage is skipped only when its output exists, has the requested size AND was produced by the
current scorer/pipeline code. Unlabeled scorer pairs stop the run (exit 3) with the pairs printed; label them in
results/tables/scorer_review_ledger.csv and rerun.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.pipeline import PIPELINE_VERSION  # noqa: E402
from rsets.scoring import SCORER_VERSION  # noqa: E402

T = ROOT / "results" / "tables"
S = ROOT / "scripts"


def current(out: Path, want_n, expect: dict) -> bool:
    try:
        d = json.loads(out.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return all(d.get(k) == v for k, v in expect.items()) and (want_n is None or (d.get("n") or 0) >= want_n)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw-dir", default=None)
    ap.add_argument("--pipeline-n", type=int, default=300)
    ap.add_argument("--det-n", type=int, default=100)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    slug = model_slug(resolve_model(a.model))
    common = ["--model", a.model, "--host", a.host] + (["--raw-dir", a.raw_dir] if a.raw_dir else [])
    stages = [
        ("clean accuracy", T / f"p0_2_clean_accuracy_{slug}.json", None, {"scorer_version": SCORER_VERSION}, [str(S / "p0_clean_accuracy.py")] + common),
        ("scorer review", None, None, {}, [str(S / "p0_scorer_review.py"), "--model", a.model]),
        ("pipeline clean", T / f"p0_3_pipeline_clean_{slug}.json", a.pipeline_n, {"scorer_version": SCORER_VERSION, "pipeline_version": PIPELINE_VERSION},
         [str(S / "p0_pipeline_clean.py"), "--limit", str(a.pipeline_n)] + common),
        ("repeatability", T / f"p0_3_determinism_{slug}.json", a.det_n, {"pipeline_version": PIPELINE_VERSION},
         [str(S / "p0_determinism.py"), "--n", str(a.det_n), "--reps", str(a.reps)] + common),
    ]
    for name, out, want_n, expect, cmd in stages:
        if out is not None and not a.force and current(out, want_n, expect):
            print(f"[skip] {name}: {out.name} is current")
            continue
        print(f"\n=== {name} ===", flush=True)
        rc = subprocess.run([sys.executable] + cmd).returncode
        if rc == 3:
            print("\nSTOPPED: label the pairs above, append them to results/tables/scorer_review_ledger.csv, then rerun this command.")
            return 3
        if rc != 0:
            print(f"\nSTOPPED: stage '{name}' failed (exit {rc})")
            return rc
    print("\n=== foundation gate ===", flush=True)
    return subprocess.run([sys.executable, str(S / "foundation_gate.py"), "--model", a.model]).returncode


if __name__ == "__main__":
    sys.exit(main())
