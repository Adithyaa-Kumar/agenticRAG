#!/usr/bin/env python3
"""Was the corrupted paragraph even READ in the single-fault run? Separates 'bypassed' (never retrieved) from 'read and resisted/healed'. Stored data only."""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.musique import hop_info, load_musique  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--model", default="primary"); ap.add_argument("--raw", default=str(ROOT / "data" / "raw" / "musique" / "musique_ans_v1.0_dev.jsonl")); a = ap.parse_args()
    slug = model_slug(resolve_model(a.model))
    rows = [json.loads(l) for l in (ROOT / "results" / "tables" / f"c1_enum_{slug}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    qs = {q["id"]: q for q in load_musique(a.raw)}
    t = defaultdict(lambda: [0, 0])                      # (hop, read?) -> [absorbed, n]
    for r in rows:
        if len(r["config"]) != 1 or r["status"] not in ("failed", "absorbed"):
            continue
        h = r["config"][0]
        idx = hop_info(qs[r["qid"]])[0][h - 1]["idx"]
        was_read = idx in r["outcomes"][""]["read"]
        t[(h, was_read)][0] += int(r["status"] == "absorbed")
        t[(h, was_read)][1] += 1
    f = lambda v: f"absorbed {v[0]}/{v[1]} = {v[0] / v[1]:.2f}" if v[1] else "n/a"
    print("Single-fault run (hop h corrupted): was the corrupted paragraph read by the agent?")
    for h in (1, 2, 3):
        print(f"  hop {h}:  read -> {f(t[(h, True)])}   never read -> {f(t[(h, False)])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
