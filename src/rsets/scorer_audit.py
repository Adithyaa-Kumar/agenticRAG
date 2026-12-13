"""Blind, stratified audit of the answer scorer.

make_sheet: samples equally from the four cells {evidence, closed-book} x {auto-correct, auto-incorrect}; the sheet hides the
automatic label (no anchoring) and the key file holds it. score: joins human labels with the key and reports error rates
with Wilson 95% intervals, per cell and overall (false positives = auto says correct, human says wrong; false negatives = the reverse).
"""
from __future__ import annotations

import csv
import math
import random
from pathlib import Path

CELLS = (("evidence", True), ("evidence", False), ("closed", True), ("closed", False))


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def make_sheet(rows: list[dict], n_per_cell: int = 20, seed: int = 0) -> tuple[list[dict], list[dict]]:
    rng = random.Random(seed)
    picked = []
    for mode, auto in CELLS:
        pool = [r for r in rows if bool(r["correct_" + ("evidence" if mode == "evidence" else "closed")]) is auto]
        for r in rng.sample(pool, min(n_per_cell, len(pool))):
            picked.append({"mode": mode, "auto": int(auto), "qid": r["qid"], "question": r["question"], "gold": r["gold"],
                           "pred": r["pred_evidence"] if mode == "evidence" else r["pred_closed"]})
    rng.shuffle(picked)
    sheet, key = [], []
    for i, p in enumerate(picked, 1):
        rid = f"r{i:03d}"
        sheet.append({"row_id": rid, "question": p["question"][:200], "gold": p["gold"], "pred": p["pred"], "human_correct": ""})
        key.append({"row_id": rid, "mode": p["mode"], "auto": p["auto"], "qid": p["qid"]})
    return sheet, key


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def read_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def score(sheet: list[dict], key: list[dict]) -> dict:
    k = {r["row_id"]: r for r in key}
    blanks = [r["row_id"] for r in sheet if r["human_correct"].strip() not in ("0", "1")]
    if blanks:
        raise ValueError(f"{len(blanks)} rows have no 0/1 label, first: {blanks[:5]}")
    recs = []
    for r in sheet:
        m = k[r["row_id"]]
        recs.append({**r, "mode": m["mode"], "auto": int(m["auto"]), "human": int(r["human_correct"])})
    out = {"n": len(recs), "cells": {}, "disagreements": [r for r in recs if r["auto"] != r["human"]]}
    for mode, auto in CELLS:
        cell = [r for r in recs if r["mode"] == mode and r["auto"] == int(auto)]
        wrong = sum(r["human"] != r["auto"] for r in cell)
        out["cells"][f"{mode}/auto={int(auto)}"] = {"n": len(cell), "errors": wrong, "error_rate": round(wrong / len(cell), 4) if cell else None,
                                                   "wilson95": [round(x, 4) for x in wilson(wrong, len(cell))]}
    for name, auto in (("false_positive", 1), ("false_negative", 0)):
        cell = [r for r in recs if r["auto"] == auto]
        wrong = sum(r["human"] != r["auto"] for r in cell)
        out[name] = {"n_auto_cell": len(cell), "errors": wrong, "rate": round(wrong / len(cell), 4) if cell else None,
                     "wilson95": [round(x, 4) for x in wilson(wrong, len(cell))]}
    return out
