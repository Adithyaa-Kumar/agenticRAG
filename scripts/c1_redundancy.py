#!/usr/bin/env python3
"""Does natural redundancy of the corrupted span explain why single faults are absorbed? Stored C1 enumeration + the MuSiQue file; no model calls.
For each single-fault configuration (hop h corrupted, everything else clean): mentions of the hop-h answer in the OTHER 19 paragraphs of the pool."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.musique import hop_info, load_musique  # noqa: E402


def mentions(ans: str, text: str) -> bool:
    return bool(re.search(r"(?<!\w)" + re.escape(ans) + r"(?!\w)", text, re.I))


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--model", default="primary"); ap.add_argument("--raw", default=str(ROOT / "data" / "raw" / "musique" / "musique_ans_v1.0_dev.jsonl")); a = ap.parse_args()
    slug = model_slug(resolve_model(a.model))
    rows = [json.loads(l) for l in (ROOT / "results" / "tables" / f"c1_enum_{slug}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    qs = {q["id"]: q for q in load_musique(a.raw)}
    cnt = defaultdict(lambda: [0, 0])          # (hop, redundant?) -> [absorbed, n]
    pooled = defaultdict(lambda: [0, 0])
    nxt = defaultdict(lambda: [0, 0])
    for r in rows:
        if len(r["config"]) != 1 or r["status"] not in ("failed", "absorbed"):
            continue
        h = r["config"][0]
        q = qs[r["qid"]]
        info, _ = hop_info(q)
        ans, idx = info[h - 1]["answer"], info[h - 1]["idx"]
        others = [p["paragraph_text"] for p in q["paragraphs"] if p["idx"] != idx]
        red = any(mentions(ans, t) for t in others)
        ab = int(r["status"] == "absorbed")
        cnt[(h, red)][0] += ab; cnt[(h, red)][1] += 1
        pooled[red][0] += ab; pooled[red][1] += 1
        if h < 3:
            nidx = info[h]["idx"]
            nm = mentions(ans, next(p["paragraph_text"] for p in q["paragraphs"] if p["idx"] == nidx))
            nxt[nm][0] += ab; nxt[nm][1] += 1
    f = lambda v: f"{v[0]}/{v[1]} = {v[0] / v[1]:.2f}" if v[1] else "n/a"
    print("ABSORBED rate of a single injected fault, by whether its answer is also stated in another pool paragraph")
    for h in (1, 2, 3):
        print(f"  hop {h}:  redundant {f(cnt[(h, True)])}   not redundant {f(cnt[(h, False)])}")
    print(f"  pooled: redundant {f(pooled[True])}   not redundant {f(pooled[False])}")
    print(f"  hops 1-2 only, answer stated in the NEXT hop's paragraph: yes {f(nxt[True])}   no {f(nxt[False])}")
    try:
        from scipy.stats import fisher_exact
        t = [[pooled[True][0], pooled[True][1] - pooled[True][0]], [pooled[False][0], pooled[False][1] - pooled[False][0]]]
        print(f"  Fisher exact (pooled 2x2) p = {fisher_exact(t)[1]:.4f}")
    except Exception:
        print("  (scipy unavailable: no p-value)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
