#!/usr/bin/env python3
"""One-time repository cleanup. Removes superseded scripts, outputs that are regenerated under model-tagged names,
leftover patch archives and caches. Never touches data/raw, models, refs, manifests, reports or your notes.

  python scripts\\cleanup_repo.py --dry-run      # list what would be removed
  python scripts\\cleanup_repo.py                # asks for confirmation, then removes (and removes itself)
"""
from __future__ import annotations

import argparse
import os
import shutil
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBSOLETE_FILES = [
    "scripts/migrate_from_repairsets.py", "tests/test_migrate.py",            # migration finished
    "scripts/p0_answer_shapes.py",                                            # exploratory; findings recorded in docs/DECISIONS.md
    "scripts/p0_scorer_audit.py", "src/rsets/scorer_audit.py", "tests/test_scorer_audit.py",   # sampling audit replaced by pair-level review
    "results/tables/p0_2_scorer_audit.csv", "results/tables/p0_2_audit_sheet.csv", "results/tables/p0_2_audit_key.csv",  # superseded by audit_dev_v1_*
    "results/tables/p0_2_clean_accuracy.json", "results/tables/p0_2_rows.jsonl",       # regenerated as *_<model>.*
    "results/tables/p0_3_pipeline_clean.json", "results/tables/p0_3_rows.jsonl",
    "data/processed/p0_inference_frame.json", "data/processed/p0_pipeline_frame.json",
]
OBSOLETE_DIRS = ["_legacy_extras", ".pytest_cache"]
SKIP_WALK = {".git", "data", "models", "refs", "results", "manifests", "reports"}
GITIGNORE_LINES = ["*.zip", "results/cache/", "__pycache__/", ".pytest_cache/"]


def rmtree_force(p: Path) -> None:
    def onerr(func, path, *_):
        os.chmod(path, stat.S_IWRITE)
        func(path)
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=onerr)
    else:
        shutil.rmtree(p, onerror=onerr)


def find_cruft() -> tuple[list[Path], list[Path]]:
    files = [ROOT / f for f in OBSOLETE_FILES if (ROOT / f).is_file()]
    files += sorted(ROOT.glob("*.zip"))
    dirs = [ROOT / d for d in OBSOLETE_DIRS if (ROOT / d).is_dir()]
    for dp, dns, _ in os.walk(ROOT):
        if Path(dp) == ROOT:
            dns[:] = [d for d in dns if d not in SKIP_WALK]
        for d in list(dns):
            if d == "__pycache__":
                dirs.append(Path(dp) / d)
                dns.remove(d)
    return files, dirs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--keep-self", action="store_true")
    a = ap.parse_args()
    files, dirs = find_cruft()
    print(f"project: {ROOT}\nfiles to remove ({len(files)}):")
    for f in files:
        print(f"  {f.relative_to(ROOT)}")
    print(f"folders to remove ({len(dirs)}):")
    for d in dirs:
        print(f"  {d.relative_to(ROOT)}/")
    gi = ROOT / ".gitignore"
    missing = [l for l in GITIGNORE_LINES if l not in (gi.read_text(encoding="utf-8").splitlines() if gi.exists() else [])]
    print(f".gitignore lines to add: {missing or 'none'}")
    if a.dry_run:
        print("\ndry run: nothing changed")
        return 0
    if not a.yes and input("\nType YES to proceed: ").strip() != "YES":
        print("aborted")
        return 1
    for f in files:
        f.unlink()
    for d in dirs:
        rmtree_force(d)
    if missing:
        with gi.open("a", encoding="utf-8") as fh:
            fh.write("\n" + "\n".join(missing) + "\n")
    print("\nclean. next: python -m pytest tests -q ; python scripts\\run_foundation.py --model primary")
    if not a.keep_self:
        try:
            Path(__file__).unlink()
            print("(removed scripts/cleanup_repo.py)")
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
