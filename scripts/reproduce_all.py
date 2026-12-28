#!/usr/bin/env python3
"""One command for every result in reports/FINAL_REPORT.md.
python scripts\\reproduce_all.py           rebuilds all tables from the saved answers and compares them with the reported numbers (no Ollama)
python scripts\\reproduce_all.py --fresh   asks the models again, about 30 hours, resumable, into results/fresh_run; nothing old is touched"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [("Phase 3: reproduction and evidence-prompt swap", ["reproduce_ablation_paper.py"]),
         ("Phase 5: evidence of ten systems", ["pair_repair.py", "--check"]),
         ("Phase 5: answers", ["pair_repair.py"]),
         ("Wider test: qwen2.5:7b", ["pair_repair_wide.py"]),
         ("Wider test: llama3.1:8b", ["pair_repair_wide.py", "--short", "--model", "llama3.1:8b"])]
P3, EV, P5, WQ, WL = "REPRO_2606_21553.md", "PAIR_REPAIR_EVIDENCE.md", "PAIR_REPAIR.md", "WIDE_TEST_qwen2.5_7b.md", "WIDE_TEST_llama3.1_8b.md"
W2, MQ, HY, PR, KN = "2WikiMultiHopQA", "MuSiQue", "hybrid search, top 10", "PairRepair (MAIN)", "joint selection inside the top 30 (KNIT-like)"
# file, first cells of the table row, {column: reported value}
CELLS = [(P3, ("plain", "plain"), {2: 43.7, 3: 54.4, 4: 66.3}), (P3, ("plain", "agent"), {2: 57.5, 3: 65.4, 4: 62.3}), (P3, ("agent", "plain"), {2: 41.1, 3: 52.0, 4: 63.8}), (P3, ("agent", "agent"), {2: 56.8, 3: 64.2, 4: 60.8}),
         (P3, ("EM",), {1: 13.1, 2: -0.7, 3: 13.8}),
         (EV, ("baseline",), {1: 74.7, 5: 89.2}), (EV, ("hybrid",), {1: 68.5, 5: 85.8}),
         (P5, ("plain RAG", "original"), {2: 75.1, 3: 57.5, 4: 65.4}), (P5, ("plain RAG", PR), {2: 89.7, 3: 62.1, 4: 70.5, 6: 4.6}), (P5, ("plain RAG", "ablation: no gap check"), {3: 61.9, 6: 4.4}), (P5, ("plain RAG", "trained ranker + gate"), {3: 62.5, 6: 5.0}),
         (P5, ("best agent", "original"), {2: 69.1, 3: 56.8, 4: 64.2}), (P5, ("best agent", PR), {2: 86.0, 3: 62.3, 4: 70.4, 6: 5.5}), (P5, ("best agent", "ablation: no gap check"), {3: 63.1, 6: 6.3}), (P5, ("best agent", "trained ranker + gate"), {3: 63.1, 6: 6.3}),
         (WQ, (W2, HY), {3: 46.9, 4: 28.2, 5: 34.1}), (WQ, (W2, PR), {3: 68.4, 4: 34.8, 5: 42.2, 6: 6.6}), (WQ, (W2, KN), {4: 29.3, 6: 1.1}), (WQ, (MQ, HY), {3: 26.7, 4: 16.4, 5: 25.8}), (WQ, (MQ, PR), {3: 30.6, 4: 18.0, 5: 27.5, 6: 1.6}), (WQ, (MQ, KN), {4: 15.6, 6: -0.8}),
         (WL, (W2, HY), {4: 25.8, 5: 32.9}), (WL, (W2, PR), {4: 29.3, 5: 37.4, 6: 3.4}), (WL, (MQ, HY), {4: 15.9, 5: 26.1}), (WL, (MQ, PR), {4: 15.7, 5: 25.7, 6: -0.2})]
VERDICTS = [(P3, "1. REPRODUCTION: PASS"), (P3, "THE PROMPT? SUPPORTED"), (P3, "PLAIN-FIRST METHOD: DROPPED"), (P5, "MAIN VERSION: SURVIVES"), (P5, "TRAINED RANKER: SURVIVES"),
            (WQ, f"{W2}: PASS"), (WQ, f"{MQ}: FAIL"), (WL, f"{W2}: PASS"), (WL, f"{MQ}: FAIL")]


def row(text: str, first: tuple[str, ...]) -> list[str] | None:
    """The first table row that starts with these cells."""
    for line in text.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if line.startswith("|") and tuple(c[: len(first)]) == first:
            return c
    return None


def compare(folder: Path, tol: float) -> tuple[int, list[str]]:
    """-> numbers and verdicts checked, list of differences"""
    n, bad, text = 0, [], {}
    for f in {x[0] for x in CELLS}:
        p = folder / f
        text[f] = p.read_text(encoding="utf-8") if p.exists() else ""
    for f, first, want in CELLS:
        c = row(text[f], first)
        for col, v in want.items():
            n += 1
            try:
                got = float(c[col].split()[0])
            except (TypeError, IndexError, ValueError):
                bad.append(f"{f}: {' / '.join(first)}: not found")
                continue
            if abs(got - v) > tol + 1e-9:
                bad.append(f"{f}: {' / '.join(first)}: reported {v}, now {got}")
    for f, v in VERDICTS:
        n += 1
        if v not in text[f]:
            bad.append(f"{f}: verdict '{v}' not found")
    return n, bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true", help="ask the models again (about 30 hours)")
    a = ap.parse_args()
    out = ROOT / "results" / "fresh_run" if a.fresh else ROOT
    env = {**os.environ, "RAG_OUT": str(out), "PYTHONIOENCODING": "utf-8"}
    for i, (name, cmd) in enumerate(STEPS, 1):
        print(f"\n===== {i}/{len(STEPS)} {name}", flush=True)
        full = [sys.executable, str(ROOT / "scripts" / cmd[0]), *cmd[1:], *([] if a.fresh or "--check" in cmd else ["--saved"])]
        if subprocess.run(full, cwd=ROOT, env=env).returncode:
            print(f"\n[FAIL] step {i} stopped. Fix the message above and run the same command again.")
            return 1
    n, bad = compare(out / "reports", 2.0 if a.fresh else 0.05)
    print(f"\n===== {n - len(bad)} of {n} reported numbers and verdicts reproduced" + (" (fresh answers, tolerance 2 points)" if a.fresh else ""))
    print("\n".join("[DIFF] " + b for b in bad) if bad else "ALL RESULTS REPRODUCED")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
