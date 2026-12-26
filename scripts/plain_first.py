#!/usr/bin/env python3
"""Plain-first escalation, tested on the released answers of arXiv 2606.21553 (no model calls).
Ask plain RAG first. Keep its answer if it is short (<= 5 words), otherwise run the agent. 5 was fixed before any tuning; other thresholds are reported, not selected.
Closest prior work: verbosity cascade between a weak and a strong model (CaSel, 2411.07858).
python scripts\\plain_first.py"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from format_gap_audit import contains, interval  # noqa: E402
from reproduce_ablation_paper import em, f1, held_out, load  # noqa: E402

CUT = 5


def score(answers: list[str], gold: list[str]) -> dict[str, np.ndarray]:
    return {"EM": np.array([em(a, g) for a, g in zip(answers, gold)]), "F1": np.array([f1(a, g) for a, g in zip(answers, gold)]), "contains": np.array([contains(a, [g]) for a, g in zip(answers, gold)])}


def main() -> int:
    plain, agent = load("baseline"), load("hybrid")
    L = ["# PLAIN-FIRST ESCALATION (released answers of arXiv 2606.21553, no model calls)"]
    for name, ids in held_out(agent).items():
        gold = [agent[q]["gold"] for q in ids]
        words = np.array([len(plain[q]["pred"].split()) for q in ids])
        P, A = (score([d[q]["pred"] for q in ids], gold) for d in (plain, agent))
        L += ["", f"## {name} half ({len(ids)} questions)", "", "| system | EM | F1 | contains | agent runs | EM minus agent [95%] | contains minus agent [95%] |", "|---|---|---|---|---|---|---|"]

        def row(label: str, keep: np.ndarray) -> None:
            s = {k: np.where(keep, P[k], A[k]) for k in P}
            d = [interval(s[k] - A[k]) for k in ("EM", "contains")]
            L.append(f"| {label} | " + " | ".join(f"{100 * s[k].mean():.1f}" for k in s) + f" | {100 * (~keep).mean():.0f}% | " + " | ".join(f"{m:+.1f} [{lo:.1f}, {hi:.1f}]" for m, lo, hi in d) + " |")

        row("agent always", np.zeros(len(ids), bool))
        row("plain RAG always", np.ones(len(ids), bool))
        row(f"**plain first, agent if > {CUT} words**", words <= CUT)
        for c in (3, 8, 12):
            row(f"same, cut {c}", words <= c)
        row("control: same share, chosen at random", np.random.default_rng(1).permutation(words <= CUT))
    L += ["", "Threat: plain RAG and the agent use different answer prompts. Plain evidence with the agent's prompt has never been run; if that single call does as well, this rule is pointless."]
    md = "\n".join(L) + "\n"
    (ROOT / "reports" / "PLAIN_FIRST.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
