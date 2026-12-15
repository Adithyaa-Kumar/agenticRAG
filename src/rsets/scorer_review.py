"""Pair-level review of the answer scorer.

Every distinct (gold, prediction) pair that is NOT trivially decided is reviewed once and stored in a ledger:
  reviewed = auto-correct but not an exact string match
           + auto-incorrect in evidence mode
           + auto-incorrect in closed-book mode when the prediction looks related to the gold (shared token, substring, similar spelling)
Trivial classes (exact matches; unrelated closed-book strings) are assumed error-free; the blind dev audit supports this (0 errors).
Ledger labels: 1 = prediction names the same real-world entity as gold, 0 = different/empty/hedged, ? = ambiguous (reported separately).
"""
from __future__ import annotations

import csv
import difflib
import re
from pathlib import Path

from rsets.data import norm
from rsets.stats import wilson
from rsets.scoring import SCORER_VERSION, entity_correct


def related(gold: str, pred: str) -> bool:
    g, p = norm(gold), norm(pred)
    if not g or not p:
        return False
    return bool(set(g.split()) & set(p.split())) or g in p or p in g or difflib.SequenceMatcher(None, g, p).ratio() >= 0.5


def collect_pairs(rows: list[dict], thr: float = 0.5) -> dict:
    """(gold, pred) -> {auto, n, review}; counts ALL rows, flags which pairs need a human/LLM-reviewer label."""
    pairs: dict = {}
    for r in rows:
        for mode, key in (("evidence", "pred_evidence"), ("closed", "pred_closed")):
            g, p = r["gold"], r[key]
            auto = entity_correct(p, g, thr)
            need = (auto and norm(p) != norm(g)) or ((not auto) and (mode == "evidence" or related(g, p)))
            d = pairs.setdefault((g, p), {"auto": auto, "n": 0, "review": need})
            d["n"] += 1
    return pairs


def read_ledger(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8", newline="") as f:
        return {(r["gold"], r["pred"]): r["human_correct"].strip() for r in csv.DictReader(f)}


def write_ledger(path: Path, ledger: dict, notes: dict | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["gold", "pred", "human_correct", "note"])
        for (g, p), lab in sorted(ledger.items()):
            w.writerow([g, p, lab, (notes or {}).get((g, p), "")])


def review_report(pairs: dict, ledger: dict) -> dict:
    need = {k: v for k, v in pairs.items() if v["review"]}
    unlabeled = sorted(k for k in need if k not in ledger)
    n_pos = sum(v["n"] for v in pairs.values() if v["auto"])        # all auto-correct rows (population)
    n_neg = sum(v["n"] for v in pairs.values() if not v["auto"])    # all auto-incorrect rows (population)
    fp = sum(v["n"] for k, v in need.items() if v["auto"] and ledger.get(k) == "0")
    fn = sum(v["n"] for k, v in need.items() if not v["auto"] and ledger.get(k) == "1")
    amb_pos = sum(v["n"] for k, v in need.items() if v["auto"] and ledger.get(k) == "?")
    amb_neg = sum(v["n"] for k, v in need.items() if not v["auto"] and ledger.get(k) == "?")
    cell = lambda errs, n: {"errors": errs, "n_auto_cell": n, "rate": round(errs / n, 4) if n else None,
                             "wilson95": [round(x, 4) for x in wilson(errs, n)]}
    return {"scorer_version": SCORER_VERSION, "pairs_total": len(pairs), "pairs_reviewed": len(need),
            "rows_reviewed": sum(v["n"] for v in need.values()), "rows_total_judgements": n_pos + n_neg,
            "unlabeled_pairs": [list(k) for k in unlabeled], "ambiguous_rows_auto_correct": amb_pos,
            "ambiguous_rows_auto_incorrect": amb_neg, "false_positive": cell(fp, n_pos), "false_negative": cell(fn, n_neg),
            "assumption": "unreviewed rows are exact matches or unrelated strings (blind dev audit: 0 errors in those classes)"}
