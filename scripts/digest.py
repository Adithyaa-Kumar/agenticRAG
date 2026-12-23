#!/usr/bin/env python3
"""Collect what the project already knows into docs/PROJECT_DIGEST.md: git history, decisions, experiments, report headlines, tables and configs."""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEY = re.compile(r"(decision|GATE|PASS|FAIL|GO\b|NO-GO|exact|accuracy|failed|absorbed)", re.I)


def headings(path: Path, pat: str, body_lines: int = 0):
    if not path.exists():
        return []
    ls = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out = []
    for i, l in enumerate(ls):
        if re.match(pat, l):
            out.append("\n".join([l] + [x for x in ls[i + 1:i + 1 + body_lines] if x.strip()]))
    return out


def main() -> int:
    L = [f"# PROJECT DIGEST (generated {time.strftime('%Y-%m-%d %H:%M')})", ""]
    try:
        g = subprocess.run(["git", "log", "--oneline", "-n", "80"], cwd=ROOT, capture_output=True, text=True).stdout
        L += ["## Git history (latest 80)", "```", g.strip(), "```", ""]
    except Exception:
        pass
    L += ["## Decisions"] + ["- " + h.replace("\n", " ")[:200] for h in headings(ROOT / "DECISION_LOG.md", r"^## ")] + [""]
    L += ["## Experiments (heading + first lines)"] + ["- " + h.replace("\n", " | ")[:420] for h in headings(ROOT / "EXPERIMENT_LOG.md", r"^## ", 2)] + [""]
    L += ["## Report headlines"]
    for r in sorted((ROOT / "reports").glob("*")) if (ROOT / "reports").exists() else []:
        if r.suffix in {".md", ".json"}:
            hits = [l.strip()[:160] for l in r.read_text(encoding="utf-8", errors="replace").splitlines() if KEY.search(l)][:5]
            L += [f"- {r.name} ({r.stat().st_size / 1e3:.0f} KB): " + " || ".join(hits)]
    L += ["", "## Result tables"] + [f"- {t.relative_to(ROOT).as_posix()} ({t.stat().st_size / 1e3:.0f} KB)" for t in sorted((ROOT / "results" / "tables").glob("*"))] if (ROOT / "results" / "tables").exists() else []
    L += ["", "## Configs"] + [f"- {c.relative_to(ROOT).as_posix()}" for c in sorted((ROOT / "configs").rglob("*.y*ml"))]
    L += ["", "## Modules"] + [f"- src/rsets/{m.name}" for m in sorted((ROOT / "src" / "rsets").glob("*.py"))]
    out = ROOT / "docs" / "PROJECT_DIGEST.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"-> {out.relative_to(ROOT)} ({len(L)} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
