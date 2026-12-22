#!/usr/bin/env python3
"""C1 premise check (no model calls): are MultiHop-RAG evidence facts SEQUENTIAL (hop 2 needs hop 1's answer) or PARALLEL (every fact matches the question)?
Proxy: a fact that shares (almost) no content words with the question must be reached through another fact (a bridge). Prints counts and random examples to read by eye."""
from __future__ import annotations

import argparse
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.data import evidence_texts, load_multihoprag, norm  # noqa: E402

STOP = set("a an the of in on at to for and or is are was were be been by with from that this which who whom what as it its their his her has have had not also after before about into over than then".split())


def words(s: str) -> set:
    return {w for w in norm(s).split() if w not in STOP and len(w) > 2}


def caps(s: str) -> set:
    return {m.strip() for m in re.findall(r"(?:[A-Z][\w&.'-]+(?:\s+[A-Z][\w&.'-]+)*)", s) if len(m) > 2}


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--raw-dir", default=str(ROOT / "data" / "raw" / "multihoprag")); ap.add_argument("--show", type=int, default=8); a = ap.parse_args()
    queries, _ = load_multihoprag(a.raw_dir)
    print("question types:", dict(Counter(q.get("question_type") for q in queries)))
    for qt in ("inference_query", "comparison_query", "temporal_query"):
        qs = [q for q in queries if q.get("question_type") == qt and evidence_texts(q)]
        n_ev = Counter(len(evidence_texts(q)) for q in qs)
        low, bridgey = 0, 0
        for q in qs:
            qw = words(q["query"])
            ov = [len(words(f) & qw) / max(1, len(words(f))) for f in evidence_texts(q)]
            fs = evidence_texts(q)
            weak = [i for i, o in enumerate(ov) if o <= 0.10]
            if weak:
                low += 1
                # a weak-overlap fact that shares a capitalised entity with another fact: candidate bridge
                if any(caps(fs[i]) & caps(fs[j]) for i in weak for j in range(len(fs)) if j != i):
                    bridgey += 1
        print(f"\n{qt}: n={len(qs)}  #evidence distribution={dict(sorted(n_ev.items()))}")
        print(f"   queries with >=1 low-overlap fact (<=10% of its words appear in the question): {low}/{len(qs)} = {low / max(1, len(qs)):.2f}")
        print(f"   ... of which that fact shares an entity with another fact (bridge candidate): {bridgey}/{len(qs)} = {bridgey / max(1, len(qs)):.2f}")
    inf = [q for q in queries if q.get("question_type") == "inference_query" and evidence_texts(q)]
    rng = random.Random(0)
    print("\n--- random inference examples (read them: is fact 2 reachable only through fact 1?) ---")
    for q in rng.sample(inf, min(a.show, len(inf))):
        print(f"\nQ: {q['query']}\nA: {q['answer']}")
        for f in evidence_texts(q):
            print(f"   - {f[:200]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
