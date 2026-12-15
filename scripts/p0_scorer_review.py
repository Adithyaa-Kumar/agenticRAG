#!/usr/bin/env python3
"""Review every non-trivial (gold, prediction) pair against the ledger; report scorer false positives / negatives.

Exit 0 = every pair labelled. Exit 3 = unlabeled pairs were printed (CSV lines) -> label them, append to
results/tables/scorer_review_ledger.csv, rerun. Labels: 1 same real-world entity, 0 different/empty/hedged, ? ambiguous.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.scorer_review import collect_pairs, read_ledger, review_report  # noqa: E402

T = ROOT / "results" / "tables"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    a = ap.parse_args()
    slug = model_slug(resolve_model(a.model))
    rows_p = T / f"p0_2_rows_{slug}.jsonl"
    if not rows_p.exists():
        print(f"[FAIL] {rows_p.name} missing -> run scripts/p0_clean_accuracy.py --model {a.model} first")
        return 2
    thr = yaml.safe_load((ROOT / "configs" / "scoring.yaml").read_text())["entity"]["threshold"]
    rows = [json.loads(l) for l in rows_p.read_text(encoding="utf-8").splitlines() if l.strip()]
    pairs = collect_pairs(rows, thr)
    rep = review_report(pairs, read_ledger(T / "scorer_review_ledger.csv"))
    (T / f"scorer_review_{slug}.json").write_text(json.dumps(rep, indent=2))
    if rep["unlabeled_pairs"]:
        print(f"{len(rep['unlabeled_pairs'])} pair(s) need a label. Copy to the ledger as gold,pred,human_correct,note:")
        w = csv.writer(sys.stdout)
        for g, p in rep["unlabeled_pairs"]:
            w.writerow([g, p, "", f"n={pairs[(g, p)]['n']} scorer={'correct' if pairs[(g, p)]['auto'] else 'incorrect'}"])
        return 3
    fp, fn = rep["false_positive"], rep["false_negative"]
    print(f"scorer v{rep['scorer_version']}: {rep['pairs_reviewed']} pairs ({rep['rows_reviewed']} rows) reviewed of {rep['rows_total_judgements']} judgements")
    print(f"false positives {fp['errors']}/{fp['n_auto_cell']} wilson95={fp['wilson95']}   false negatives {fn['errors']}/{fn['n_auto_cell']} wilson95={fn['wilson95']}")
    print(f"ambiguous rows: {rep['ambiguous_rows_auto_correct'] + rep['ambiguous_rows_auto_incorrect']}")
    print(f"report -> results/tables/scorer_review_{slug}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
