#!/usr/bin/env python3
"""Where does the clean pipeline lose the answer? Reads stored rows only (no LLM calls, seconds).

Failure stage for a wrong final answer:
  specialist_loss : no finding mentions the gold answer (specialists dropped it or never held it)
  arbiter_loss    : some finding mentions gold, the arbiter still answered wrong/UNKNOWN
Also: accuracy by number of gold-holding slices, and by the arbiter's UNKNOWN rate.
"""
import argparse, collections, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.data import norm  # noqa: E402
from rsets.pipeline import is_none  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--show", type=int, default=6)
    a = ap.parse_args()
    slug = model_slug(resolve_model(a.model))
    rows = [json.loads(l) for l in (ROOT / "results" / "tables" / f"p0_3_rows_{slug}.jsonl").read_text(encoding="utf-8").splitlines()]
    stage, by_k, unk = collections.Counter(), collections.defaultdict(lambda: [0, 0]), 0
    bad = []
    for r in rows:
        g = norm(r["gold"])
        mentioned = any(g and g in norm(f) for f in r["findings"])
        k = sum(r["slice_has_gold"])
        by_k[k][0] += 1; by_k[k][1] += bool(r["correct_pipeline"])
        unk += "unknown" in norm(r["answer"])
        if not r["correct_pipeline"]:
            stage["arbiter_loss" if mentioned else "specialist_loss"] += 1
            bad.append((mentioned, r))
    n, w = len(rows), sum(stage.values())
    print(f"n={n} wrong={w} ({w/n:.1%})  UNKNOWN answers={unk}")
    print("failure stage:", dict(stage))
    print("accuracy by #gold-holding slices:", {k: f"{v[1]}/{v[0]}={v[1]/v[0]:.2f}" for k, v in sorted(by_k.items())})
    nn = sum(is_none(f) for r in rows for f, h in zip(r["findings"], r["slice_has_gold"]) if h)
    tot = sum(h for r in rows for h in r["slice_has_gold"])
    print(f"gold-holding specialists answering NONE: {nn}/{tot}")
    for m, r in bad[: a.show]:
        print("\nQ:", r["question"][:160], "\n gold:", r["gold"], "| answer:", r["answer"], "| gold in findings:", m)
        for f, h in zip(r["findings"], r["slice_has_gold"]):
            print(f"   [{'GOLD' if h else 'dist'}] {f[:150]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
