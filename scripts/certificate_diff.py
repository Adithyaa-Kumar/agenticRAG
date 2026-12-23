#!/usr/bin/env python3
"""Where do certificate passes disagree? Per prompt kind (closed / t1 / t2 / final): exact, normalised and parsed-action differences against a reference pass; examples. No model calls."""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.agent_rag import _parse  # noqa: E402


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", s.lower())).strip()


def diff(ref: dict, other: dict) -> dict:
    kinds = defaultdict(lambda: {"n": 0, "exact_diff": 0, "norm_diff": 0, "parsed_diff": 0, "examples": []})
    for k in sorted(set(ref) & set(other)):
        kd = kinds[k.rsplit(":", 1)[1]]
        kd["n"] += 1
        if ref[k] != other[k]:
            kd["exact_diff"] += 1
            kd["norm_diff"] += int(norm(ref[k]) != norm(other[k]))
            pd = _parse(ref[k]) != _parse(other[k])
            kd["parsed_diff"] += int(pd)
            if len(kd["examples"]) < 2:
                kd["examples"].append((k, ref[k][:80], other[k][:80]))
    return kinds


def main() -> int:
    ref_label = sys.argv[1] if len(sys.argv) > 1 else "r1"
    d = ROOT / "results" / "certificate"
    runs = {p.stem: json.loads(p.read_text(encoding="utf-8"))["outputs"] for p in sorted(d.glob("*.json"))}
    if ref_label not in runs:
        print(f"no pass {ref_label}")
        return 2
    for lab, out in runs.items():
        if lab == ref_label:
            continue
        print(f"\n== {lab} vs {ref_label}")
        for kind, v in sorted(diff(runs[ref_label], out).items()):
            print(f"  {kind:6} n={v['n']:3}  exact_diff={v['exact_diff']:3}  normalised_diff={v['norm_diff']:3}  parsed_action_diff={v['parsed_diff']:3}")
            for ex in v["examples"]:
                print(f"      {ex[0]}\n        ref  : {ex[1]!r}\n        other: {ex[2]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
