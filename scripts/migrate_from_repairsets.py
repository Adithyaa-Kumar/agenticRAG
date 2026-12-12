#!/usr/bin/env python3
"""Consolidate the old `repairsets` folder into this project (rag) and delete it.

Moves by renaming (instant, no copy, on the same drive):  data/raw  models  refs  manifests
(including hidden `.<name>.complete` markers, so `setup_resources.py download` still sees them as done).

Safety rules
  * never overwrites: a path that already exists with different content is a CONFLICT and blocks deletion
  * any file you edited or created in the old folder that this project does not already contain
    is copied to  _legacy_extras/  before the old folder is removed
  * the old folder is deleted only after every move is verified and no conflict exists
  * git history of the old folder is dropped unless --keep-git is given

  python scripts/migrate_from_repairsets.py --dry-run     # show the plan, change nothing
  python scripts/migrate_from_repairsets.py               # asks for confirmation
"""
from __future__ import annotations

import argparse
import filecmp
import os
import shutil
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOVE_DIRS = ("data/raw", "models", "refs", "manifests")
OBSOLETE_ZIPS = ("repairsets_resource_kit.zip", "r2_patch.zip")
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git"}


# --------------------------------------------------------------------------- helpers
def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024
    return f"{n:.1f} GB"


def size_of(p: Path) -> int:
    if p.is_file():
        return p.stat().st_size
    total = 0
    for dp, _, fns in os.walk(p):
        for fn in fns:
            try:
                total += (Path(dp) / fn).stat().st_size
            except OSError:
                pass
    return total


def _chmod_retry(func, path, *_):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def rmtree_force(p: Path) -> None:
    """rmtree that also removes read-only files (git objects on Windows)."""
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=_chmod_retry)
    else:
        shutil.rmtree(p, onerror=_chmod_retry)


def move_into(src: Path, dst: Path, conflicts: list, moved: list) -> None:
    """Move src to dst. Directories are merged; existing different files are conflicts; identical ones are dropped."""
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        moved.append((src, dst))
        return
    if src.is_dir() and dst.is_dir():
        for child in sorted(src.iterdir()):
            move_into(child, dst / child.name, conflicts, moved)
        try:
            src.rmdir()
        except OSError:
            pass
        return
    if src.is_file() and dst.is_file() and filecmp.cmp(src, dst, shallow=False):
        src.unlink()
        return
    conflicts.append((src, dst))


def find_extras(src: Path, dst: Path) -> list[Path]:
    """Files left in src that dst does not already contain byte-for-byte (relative paths)."""
    extras = []
    for dp, dns, fns in os.walk(src):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            fp = Path(dp) / fn
            rel = fp.relative_to(src)
            if rel.parent == Path(".") and rel.name in OBSOLETE_ZIPS:
                continue
            twin = dst / rel
            if twin.is_file() and filecmp.cmp(fp, twin, shallow=False):
                continue
            extras.append(rel)
    return sorted(extras)


# --------------------------------------------------------------------------- main routine
def run(src: Path, dst: Path, *, dry_run: bool = False, assume_yes: bool = False, keep_git: bool = False,
        out=print) -> int:
    src, dst = src.resolve(), dst.resolve()
    if not src.is_dir():
        out(f"nothing to migrate: {src} does not exist")
        return 0
    if not (dst / "scripts" / "setup_resources.py").is_file():
        out(f"ERROR: {dst} does not look like the rag project (scripts/setup_resources.py missing)")
        return 2
    if src == dst or src in dst.parents or dst in src.parents:
        out("ERROR: source and destination overlap")
        return 2
    cwd = Path.cwd().resolve()
    if cwd == src or src in cwd.parents:
        out(f"ERROR: your terminal is inside the old folder ({cwd}).\n  cd {dst}  and run again; "
            "Windows cannot delete a folder that is a current directory.")
        return 2

    plan = []
    for sub in MOVE_DIRS:
        base = src / sub
        if base.is_dir():
            for entry in sorted(base.iterdir()):
                plan.append((entry, dst / sub / entry.name))
    zips = [p for d in (src, src.parent) for n in OBSOLETE_ZIPS if (p := d / n).is_file()]

    out(f"source      : {src}\ndestination : {dst}\n")
    out("will MOVE:")
    for s, d in plan:
        out(f"  {s.relative_to(src)}  ({human(size_of(s))})  ->  {d.relative_to(dst)}")
    if not plan:
        out("  (nothing under data/raw, models, refs, manifests)")
    if zips:
        out("will DELETE obsolete archives:")
        for z in zips:
            out(f"  {z}")
    git = src / ".git"
    out(f"git history : {'moved to rag (--keep-git)' if keep_git and git.exists() else 'dropped (add --keep-git to carry it over)' if git.exists() else 'none found'}")
    out("then      : preserve any edited/new files in _legacy_extras/, verify, delete the old folder\n")

    if dry_run:
        out("dry run: nothing changed")
        return 0
    if not assume_yes and input("Type YES to proceed: ").strip() != "YES":
        out("aborted, nothing changed")
        return 1

    conflicts: list = []
    moved: list = []
    for s, d in plan:
        move_into(s, d, conflicts, moved)
    if conflicts:
        out("\nCONFLICTS (destination already has different content); the old folder is kept:")
        for s, d in conflicts:
            out(f"  {s}  vs  {d}")
        out("resolve these by hand (keep one side), then run this script again")
        return 1
    bad = [s for s, d in moved if s.exists() or not d.exists()]
    if bad:
        out(f"ERROR: move verification failed for {bad[:5]}; old folder kept")
        return 1

    if keep_git and git.exists() and not (dst / ".git").exists():
        shutil.move(str(git), str(dst / ".git"))

    extras = find_extras(src, dst)
    if extras:
        for rel in extras:
            target = dst / "_legacy_extras" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / rel, target)
        out(f"preserved {len(extras)} file(s) you changed or added -> _legacy_extras/")
        for rel in extras[:20]:
            out(f"  {rel}")

    for z in zips:
        z.unlink()
    try:
        rmtree_force(src)
    except OSError as e:
        out(f"WARNING: could not delete {src} ({e}). Close VS Code windows/terminals using it and delete it manually.")
        return 1

    out(f"\ndone. old folder removed. top level of {dst.name}/:")
    for p in sorted(dst.iterdir()):
        if p.name.startswith(".git") or p.name in SKIP_DIRS:
            continue
        out(f"  {p.name + ('/' if p.is_dir() else ''):<18}{human(size_of(p)):>10}")
    out("\nnext: python scripts/setup_resources.py verify --no-hash   (expect RESOURCE GATE: PASS)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=ROOT.parent / "repairsets", help="old folder (default: ../repairsets)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    ap.add_argument("--keep-git", action="store_true", help="carry the old .git folder over")
    a = ap.parse_args(argv)
    return run(a.src, ROOT, dry_run=a.dry_run, assume_yes=a.yes, keep_git=a.keep_git)


if __name__ == "__main__":
    sys.exit(main())
