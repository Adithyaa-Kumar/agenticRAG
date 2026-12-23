#!/usr/bin/env python3
"""Repo housekeeping. Nothing is deleted except regenerable caches. Modes:
  inventory : sizes by top-level folder, largest files, root-level zips, git tracked/untracked counts
  plan      : DRY RUN, lists what `apply` would move (default)
  apply     : moves candidates to <repo>/../_archive/<stamp>/ (outside git) and writes MANIFEST.txt; regenerable caches are removed
  restore S : moves everything listed in _archive/S/MANIFEST.txt back
Protected, never touched: data/raw, models, refs, manifests, reports, results/tables, results/cache, notes, .git, .venv."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTECTED = ["data/raw", "models", "refs", "manifests", "reports", "results/tables", "results/cache", "notes", ".git", ".venv"]
CACHE_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
SUPERSEDED_SCRIPTS = ["scripts/p0_prompt_probe.py", "scripts/p0_raw_probe.py", "scripts/p0_inspect_slices.py", "scripts/p0_diagnose_pipeline.py", "scripts/cleanup_repo.py"]
JUNK_SUFFIX = (".bak", ".orig", ".tmp", ".rej", "~")


def protected(root: Path, p: Path) -> bool:
    rel = p.relative_to(root).as_posix()
    return any(rel == q or rel.startswith(q + "/") for q in PROTECTED)


def plan(root: Path) -> dict:
    caches, move = [], []
    for p in root.rglob("*"):
        if ".venv" in p.parts or ".git" in p.parts or protected(root, p):
            continue
        if p.is_dir() and p.name in CACHE_DIRS:
            caches.append(p)
    for p in root.glob("*.zip"):
        move.append((p, "root patch zips (already extracted)"))
    for s in SUPERSEDED_SCRIPTS:
        if (root / s).exists():
            move.append((root / s, "superseded one-off diagnostic (history in docs/DECISIONS.md and git)"))
    for p in root.rglob("*"):
        if p.is_file() and p.name.endswith(JUNK_SUFFIX) and ".git" not in p.parts and ".venv" not in p.parts and not protected(root, p):
            move.append((p, "backup/temp file"))
    return {"caches": caches, "move": move}


def size(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else p.stat().st_size


def inventory(root: Path) -> None:
    print(f"REPO {root}\n\nTop-level sizes:")
    for p in sorted(root.iterdir(), key=lambda x: -size(x) if x.name not in {".git", ".venv"} else 0):
        if p.name in {".venv"}:
            continue
        print(f"  {size(p) / 1e6:9.2f} MB  {p.name}{'/' if p.is_dir() else ''}")
    files = [f for f in root.rglob("*") if f.is_file() and ".git" not in f.parts and ".venv" not in f.parts]
    print("\nLargest 12 files:")
    for f in sorted(files, key=lambda f: -f.stat().st_size)[:12]:
        print(f"  {f.stat().st_size / 1e6:9.2f} MB  {f.relative_to(root).as_posix()}")
    print("\nRoot-level zips:", [z.name for z in root.glob("*.zip")] or "none")
    try:
        tr = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True).stdout.split()
        un = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=root, capture_output=True, text=True).stdout.split()
        print(f"git: {len(tr)} tracked files, {len(un)} untracked (not ignored)")
        print("tracked zips:", [t for t in tr if t.endswith('.zip')] or "none")
    except Exception as e:
        print("git unavailable:", e)


def apply(root: Path, pl: dict, stamp: str) -> Path:
    arch = root.parent / "_archive" / stamp
    arch.mkdir(parents=True, exist_ok=True)
    lines = []
    for p, why in pl["move"]:
        dst = arch / p.relative_to(root)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(dst))
        lines.append(f"{p} -> {dst}   # {why}")
    for c in pl["caches"]:
        shutil.rmtree(c, ignore_errors=True)
    (arch / "MANIFEST.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return arch


def restore(root: Path, stamp: str) -> int:
    man = root.parent / "_archive" / stamp / "MANIFEST.txt"
    n = 0
    for line in man.read_text(encoding="utf-8").splitlines():
        src, rest = line.split(" -> ", 1)
        dst = rest.split("   # ")[0]
        Path(src).parent.mkdir(parents=True, exist_ok=True)
        if not Path(src).exists() and Path(dst).exists():
            shutil.move(dst, src)
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", default="plan", choices=["inventory", "plan", "apply", "restore"])
    ap.add_argument("stamp", nargs="?", default="")
    a = ap.parse_args()
    if a.mode == "inventory":
        inventory(ROOT)
        return 0
    if a.mode == "restore":
        print(f"restored {restore(ROOT, a.stamp)} items from _archive/{a.stamp}")
        return 0
    pl = plan(ROOT)
    print(f"{len(pl['caches'])} regenerable cache dirs (would be removed); {len(pl['move'])} items to move to {ROOT.parent / '_archive'}:")
    for p, why in pl["move"]:
        print(f"  {p.relative_to(ROOT).as_posix():45} {size(p) / 1e3:9.1f} KB   {why}")
    if a.mode == "apply":
        stamp = time.strftime("%Y%m%d_%H%M%S")
        arch = apply(ROOT, pl, stamp)
        print(f"\nmoved -> {arch}\nundo: python scripts\\housekeeping.py restore {stamp}\nthen: git add -A; git commit -m \"housekeeping: archive patch zips and superseded diagnostics\"")
    else:
        print("\nDRY RUN. Nothing changed. Apply with: python scripts\\housekeeping.py apply")
    return 0


if __name__ == "__main__":
    sys.exit(main())
