#!/usr/bin/env python3
"""Blind stratified audit of the scorer.   make -> label results/tables/p0_2_audit_sheet.csv yourself -> score"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.scorer_audit import make_sheet, read_csv, score, write_csv  # noqa: E402

T = ROOT / "results" / "tables"
SHEET, KEY = T / "p0_2_audit_sheet.csv", T / "p0_2_audit_key.csv"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["make", "score"])
    ap.add_argument("--n-per-cell", type=int, default=20)
    a = ap.parse_args()
    if a.cmd == "make":
        rows = [json.loads(l) for l in (T / "p0_2_rows.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        sheet, key = make_sheet(rows, a.n_per_cell)
        write_csv(SHEET, sheet, ["row_id", "question", "gold", "pred", "human_correct"])
        write_csv(KEY, key, ["row_id", "mode", "auto", "qid"])
        print(f"{len(sheet)} rows -> {SHEET.relative_to(ROOT)}\nFill human_correct with 1 (pred answers the question correctly given gold) or 0.")
        print("Do NOT open the key file until you are done. Then: python scripts\\p0_scorer_audit.py score")
        return 0
    try:
        rep = score(read_csv(SHEET), read_csv(KEY))
    except ValueError as e:
        print(f"[FAIL] {e}")
        return 2
    (T / "p0_2_scorer_audit_report.json").write_text(json.dumps(rep, indent=2))
    print(f"n={rep['n']}")
    for k, v in rep["cells"].items():
        print(f"  {k:<18} n={v['n']:>3} errors={v['errors']:>2} rate={v['error_rate']} wilson95={v['wilson95']}")
    for k in ("false_positive", "false_negative"):
        v = rep[k]
        print(f"{k:<15} {v['errors']}/{v['n_auto_cell']} rate={v['rate']} wilson95={v['wilson95']}")
    print(f"\ndisagreements ({len(rep['disagreements'])}):")
    for r in rep["disagreements"]:
        print(f"  [{r['mode']}] gold={r['gold']!r} pred={r['pred']!r} auto={r['auto']} human={r['human']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
