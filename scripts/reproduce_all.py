#!/usr/bin/env python3
"""One command for every result of the paper (all runs up to 2026-12-31, without the Title Anchors comparison).
python scripts\\reproduce_all.py           rebuilds all tables from the saved answers and compares them with the reported numbers (no Ollama)
python scripts\\reproduce_all.py --fresh   asks the models again for Phase 3, Phase 5 and the wider test, about 30 hours, resumable, into results/fresh_run; nothing old is touched"""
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
LATER = [("Answer order, 2Wiki", ["answer_order.py", "--part", "2wiki"]), ("Answer order, HotpotQA", ["answer_order.py", "--part", "hotpot"]), ("Answer order, 2Wiki, llama3.1:8b", ["answer_order.py", "--part", "2wiki", "--short", "--model", "llama3.1:8b"]),
         ("Wikipedia scale, evidence", ["pair_repair_wiki.py"]), ("Wikipedia scale, answers", ["wiki_answers.py"]), ("Wikipedia scale, llama3.1:8b", ["wiki_answers.py", "--part", "B", "--model", "llama3.1:8b"]),
         ("Nine agent configurations", ["nine_agents.py"]), ("Second study, evidence", ["equal_passages.py", "--check"]), ("Second study, full agent", ["equal_passages.py"]), ("Second study, best system", ["equal_passages.py", "--system", "baseline_b"]),
         ("Saved answer logs", ["audit_logs.py"])]                       # rebuilt from saved answers only
NO_SAVED = ("pair_repair_wiki.py", "nine_agents.py", "audit_logs.py")    # these never ask a model
P3, EV, P5, WQ, WL = "REPRO_2606_21553.md", "PAIR_REPAIR_EVIDENCE.md", "PAIR_REPAIR.md", "WIDE_TEST_qwen2.5_7b.md", "WIDE_TEST_llama3.1_8b.md"
W2, MQ, HY, PR, KN = "2WikiMultiHopQA", "MuSiQue", "hybrid search, top 10", "PairRepair (MAIN)", "joint selection inside the top 30 (KNIT-like)"
O2, OH, OL, WS, WA, WB, NA, SE, SM, SB = ("ANSWER_ORDER_2wiki_qwen2.5_7b.md", "ANSWER_ORDER_hotpot_qwen2.5_7b.md", "ANSWER_ORDER_2wiki_llama3.1_8b.md", "WIKI_SCALE.md", "WIKI_ANSWERS_qwen2.5_7b.md", "WIKI_ANSWERS_llama3.1_8b_B.md", "NINE_AGENTS.md",
                                        "EQUAL_PASSAGES_evidence.md", "EQUAL_PASSAGES_main_system_qwen2.5_7b.md", "EQUAL_PASSAGES_baseline_b_qwen2.5_7b.md")
SA, SG, SW, FA, FX = "A. paper's plain RAG", "A. paper's best agent", "B. BM25 over all of Wikipedia", "full agent", "two fixed searches (their best system)"
READ1, READ2 = "JSON, answer first (paper)", "JSON, reasoning first"
N5, NN, NP = "plain RAG, 5 passages", "plain RAG, as many passages", "plain RAG, as many passages + PairRepair"
# file, first cells of the table row, {column: reported value}
CELLS = [(P3, ("plain", "plain"), {2: 43.7, 3: 54.4, 4: 66.3}), (P3, ("plain", "agent"), {2: 57.5, 3: 65.4, 4: 62.3}), (P3, ("agent", "plain"), {2: 41.1, 3: 52.0, 4: 63.8}), (P3, ("agent", "agent"), {2: 56.8, 3: 64.2, 4: 60.8}),
         (P3, ("EM",), {1: 13.1, 2: -0.7, 3: 13.8}),
         (EV, ("baseline",), {1: 74.7, 5: 89.2}), (EV, ("hybrid",), {1: 68.5, 5: 85.8}),
         (P5, ("plain RAG", "original"), {2: 75.1, 3: 57.5, 4: 65.4}), (P5, ("plain RAG", PR), {2: 89.7, 3: 62.1, 4: 70.5, 6: 4.6}), (P5, ("plain RAG", "ablation: no gap check"), {3: 61.9, 6: 4.4}), (P5, ("plain RAG", "trained ranker + gate"), {3: 62.5, 6: 5.0}),
         (P5, ("best agent", "original"), {2: 69.1, 3: 56.8, 4: 64.2}), (P5, ("best agent", PR), {2: 86.0, 3: 62.3, 4: 70.4, 6: 5.5}), (P5, ("best agent", "ablation: no gap check"), {3: 63.1, 6: 6.3}), (P5, ("best agent", "trained ranker + gate"), {3: 63.1, 6: 6.3}),
         (WQ, (W2, HY), {3: 46.9, 4: 28.2, 5: 34.1}), (WQ, (W2, PR), {3: 68.4, 4: 34.8, 5: 42.2, 6: 6.6}), (WQ, (W2, KN), {4: 29.3, 6: 1.1}), (WQ, (MQ, HY), {3: 26.7, 4: 16.4, 5: 25.8}), (WQ, (MQ, PR), {3: 30.6, 4: 18.0, 5: 27.5, 6: 1.6}), (WQ, (MQ, KN), {4: 15.6, 6: -0.8}),
         (WL, (W2, HY), {4: 25.8, 5: 32.9}), (WL, (W2, PR), {4: 29.3, 5: 37.4, 6: 3.4}), (WL, (MQ, HY), {4: 15.9, 5: 26.1}), (WL, (MQ, PR), {4: 15.7, 5: 25.7, 6: -0.2})]
LATER_CELLS = [(O2, ("hybrid search", READ1), {2: 46.6, 3: 25.8, 5: 18.0}), (O2, ("hybrid search", READ2), {3: 32.5, 5: 56.7}), (O2, ("PairRepair, one change", READ1), {2: 65.2, 3: 31.7, 5: 18.7}), (O2, ("PairRepair, one change", READ2), {3: 38.6, 5: 66.0}),
               (O2, ("repair set", READ1), {2: 80.4, 3: 32.5, 5: 15.3}), (O2, ("repair set", READ2), {3: 40.2, 5: 69.3}),
               (OH, ("plain RAG after PairRepair", READ1), {3: 64.4}), (OH, ("plain RAG after PairRepair", READ2), {3: 63.7}), (OH, ("paper's best agent", READ1), {3: 55.3}), (OH, ("paper's best agent", READ2), {3: 56.4}),
               (WS, (SA,), {2: 74.7, 4: 89.2, 5: 83.7, 6: 9.0}), (WS, (SG,), {2: 68.5, 4: 85.8, 5: 78.9, 6: 10.4}), (WS, (SW,), {2: 38.3, 5: 57.4, 6: 19.1}),
               (WA, (SA,), {3: 74.7, 4: 57.7, 6: 3.6}), (WA, (SG,), {4: 56.2, 6: 3.8}), (WA, (SW,), {3: 38.3, 4: 44.4, 6: 8.2}), (WB, (SW,), {3: 38.3, 4: 41.1, 5: 50.3, 6: 5.7, 7: 5.6}),
               (SE, (N5,), {3: 29.4, 4: 29.4, 6: 61.4}), (SE, (FX,), {1: 2.0, 2: 8.5, 3: 57.3, 4: 37.2, 5: 20.1, 6: 68.3, 7: 31.1, 8: 11.0, 9: 75.5}), (SE, ("agent without decomposition",), {1: 4.1, 2: 7.5, 3: 50.8, 4: 34.8, 5: 16.0, 6: 66.3, 7: 31.5, 8: 15.5, 9: 70.8}),
               (SE, (FA,), {1: 5.1, 2: 9.7, 3: 45.6, 4: 37.1, 5: 8.5, 6: 68.2, 7: 31.1, 8: 22.6, 9: 70.7})]
ANSWERS = "## Answers"                                                   # the second study's reports hold two tables with the same row names; these rows are in the second
LATER_CELLS += [(SM + ANSWERS, (k,), {1: e, 2: f}) for k, e, f in ((N5, 30.3, 39.3), (NN, 33.2, 42.2), (FA, 37.9, 48.2), (NP, 44.8, 54.8), (FA + " + PairRepair", 46.0, 56.8))]
LATER_CELLS += [(SB + ANSWERS, (k,), {1: e, 2: f}) for k, e, f in ((N5, 30.3, 39.3), (NN, 32.6, 42.0), (FX, 39.2, 49.8), (NP, 43.4, 55.0), (FX + " + PairRepair", 45.2, 56.3))]
VERDICTS = [(P3, "1. REPRODUCTION: PASS"), (P3, "THE PROMPT? SUPPORTED"), (P3, "PLAIN-FIRST METHOD: DROPPED"), (P5, "MAIN VERSION: SURVIVES"), (P5, "TRAINED RANKER: SURVIVES"),
            (WQ, f"{W2}: PASS"), (WQ, f"{MQ}: FAIL"), (WL, f"{W2}: PASS"), (WL, f"{MQ}: FAIL")]
LATER_VERDICTS = [(O2, "two-chain questions: PASS**   gain with reasoning first minus gain with answer first +15.3 [5.3, 25.3]"), (O2, "all question types: FAIL**   +1.1 [-1.6, 3.8]"), (OL, "two-chain questions: FAIL**   gain with reasoning first minus gain with answer first +8.0 [0.0, 16.0]"),
                  (OH, "answer first -2.6 [-4.9, -0.3] HURTS; reasoning first -0.5 [-3.0, 2.2] NO DIFFERENCE SHOWN"), (OH, "answer first +6.5 [5.0, 8.1]; reasoning first +6.8 [5.1, 8.5]"),
                  *((WS, f"{k}: PASS") for k in (SA, SG, SW)), *((WA, f"{k}: PASS") for k in (SA, SG, SW)), (WA, "AT SCALE: PASS**   part B, best pair minus best single passage +9.9 [7.4, 12.3]"), (WB, f"{SW}: PASS**   EM +5.7 [4.1, 7.4]"),
                  (NA, "FROM ITS EVIDENCE: SUPPORTED"), (NA, "CONFIRMATION, other held-out questions: 998"),
                  (SM, "REAL GAIN**   EM +4.7 [2.6, 6.9]"), (SM, "PASS**   EM +11.6 [9.4, 13.8]"), (SM, "BETTER**   EM +6.9 [4.4, 9.5]"), (SM, "PairRepair on their system: +8.1 [6.2, 10.1]"), (SM, "+1.2 [-0.8, 3.2]"),
                  (SB, "REAL GAIN**   EM +6.6 [4.4, 8.8]"), (SB, "PASS**   EM +10.8 [8.7, 13.0]"), (SB, "BETTER**   EM +4.2 [1.9, 6.5]"), (SB, "PairRepair on their system: +6.0 [4.4, 7.6]"), (SB, "+1.8 [-0.1, 3.7]")]


def row(text: str, first: tuple[str, ...]) -> list[str] | None:
    """The first table row that starts with these cells."""
    for line in text.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if line.startswith("|") and tuple(c[: len(first)]) == first:
            return c
    return None


def compare(folder: Path, tol: float, cells: list = CELLS, verdicts: list = VERDICTS) -> tuple[int, list[str]]:
    """-> numbers and verdicts checked, list of differences"""
    n, bad, text = 0, [], {}
    for f in {x[0] for x in [*cells, *verdicts]}:
        p = folder / f.removesuffix(ANSWERS)
        text[f] = p.read_text(encoding="utf-8") if p.exists() else ""
        text[f] = text[f].partition(ANSWERS)[2] if f.endswith(ANSWERS) else text[f]
    for f, first, want in cells:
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
    for f, v in verdicts:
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
    steps = STEPS if a.fresh else STEPS + LATER
    for i, (name, cmd) in enumerate(steps, 1):
        print(f"\n===== {i}/{len(steps)} {name}", flush=True)
        full = [sys.executable, str(ROOT / "scripts" / cmd[0]), *cmd[1:], *([] if a.fresh or "--check" in cmd or cmd[0] in NO_SAVED else ["--saved"])]
        if subprocess.run(full, cwd=ROOT, env=env).returncode:
            print(f"\n[FAIL] step {i} stopped. Fix the message above and run the same command again.")
            return 1
    n, bad = compare(out / "reports", 2.0) if a.fresh else compare(out / "reports", 0.05, CELLS + LATER_CELLS, VERDICTS + LATER_VERDICTS)
    print(f"\n===== {n - len(bad)} of {n} reported numbers and verdicts reproduced" + (" (fresh answers, tolerance 2 points)" if a.fresh else ""))
    print("\n".join("[DIFF] " + b for b in bad) if bad else "ALL RESULTS REPRODUCED")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
