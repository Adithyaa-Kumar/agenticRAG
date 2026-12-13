#!/usr/bin/env python3
"""P0.2a: what do gold answers look like per question type? (decides the scoring rule from data)"""
from __future__ import annotations

import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.data import load_multihoprag, norm  # noqa: E402


def main() -> int:
    queries, _ = load_multihoprag(ROOT / "data" / "raw" / "multihoprag")
    by = defaultdict(list)
    for q in queries:
        by[q["question_type"]].append(q)
    rng = random.Random(0)
    for t, qs in sorted(by.items()):
        golds = [norm(q["answer"]) for q in qs]
        words = sorted(len(g.split()) for g in golds)
        c = Counter(golds)
        yn = sum(c[k] for k in ("yes", "no"))
        print(f"\n== {t}: n={len(qs)}  yes/no={yn / len(qs):.1%}  words p50={words[len(words) // 2]} max={words[-1]}")
        print("   top answers:", c.most_common(4))
        for q in rng.sample(qs, 3):
            print(f"   Q: {q['query'][:110]}\n   A: {q['answer']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())