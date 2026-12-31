#!/usr/bin/env python3
"""Blind hand check of 100 saved Phase 3 answers. Rules: reports/HAND_CHECK_RULES.md, fixed before the sample was drawn. No model.
python scripts\\hand_check.py                          writes results/tables/hand_check.xlsx and its key (never overwrites a sheet)
python scripts\\hand_check.py --score FILE.xlsx        after every row is marked"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import numpy as np

import pair_repair as P
import reproduce_ablation_paper as R

KINDS, WRONG, RIGHT = ("plain", "agent"), 45, 5
MARKS = ("correct", "wrong", "unsure")
HEAD = ("No.", "Question", "Reference answer", "Model answer", "Your mark", "Note (optional)")
KEY, SHEET = R.TABLES / "hand_check_key.json", R.TABLES / "hand_check.xlsx"


def answers() -> dict[str, dict[str, tuple[str, str, str, float]]]:
    """prompt -> question id -> (question, reference, answer, exact match), all on plain RAG's evidence"""
    log = P.read_log(R.TABLES / "swap_2606_21553_qwen2.5_7b.jsonl", lambda x: (x["evidence"], x["prompt"], x["qid"]))
    samples, _, data = R.plan(500)
    out = {k: {} for k in KINDS}
    for q in (q for s in samples for q in s):
        text, gold = R.parse_plain(data["plain"][q]["prompt"])[1], data["plain"][q]["gold"]
        for k in KINDS:
            a = R.parse_answer(k, log["plain", k, q]["response"])
            out[k][q] = text, gold, a, R.em(a, gold)
    return out


def draw(A: dict) -> list[tuple[str, str]]:
    """(prompt, question id), 100 different questions in mixed order"""
    rng, used, rows = random.Random(0), set(), []
    for k in KINDS:
        for right, n in ((0.0, WRONG), (1.0, RIGHT)):
            pick = rng.sample(sorted(q for q, x in A[k].items() if x[3] == right and q not in used), n)
            used |= set(pick)
            rows += [(k, q) for q in pick]
    rng.shuffle(rows)
    return rows


def write(A: dict, rows: list):
    from openpyxl import Workbook
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    wb, last = Workbook(), len(rows) + 1
    font, bold, wrap, line = Font(name="Arial", size=11), Font(name="Arial", size=11, bold=True), Alignment(wrap_text=True, vertical="top"), Border(bottom=Side(style="thin", color="D9D9D9"))
    g = wb.active
    g.title = "How to mark"
    for r in [("Hand check of 100 answers",), (), ("Only fill the yellow column 'Your mark' on the sheet 'Answers'. Choose from the list in the cell.",), ("Compare the model answer with the reference answer only. Do not look anything up.",), (),
              ("Mark", "When"), ("correct", "Same answer in other words, another form or with more detail, and nothing that contradicts it"), ("wrong", "Another answer, a refusal, or several answers without choosing one"), ("unsure", "You cannot tell"), (),
              ("Example: reference answer", "Example: model answer", "Mark"), ("Paris", "The capital is Paris, France.", "correct"), ("Paris", "Lyon", "wrong"), ("1998", "It was released in the late 1990s.", "unsure"), (),
              ("Progress",), ("marked so far", f"=COUNTA(Answers!E2:E{last})"), ("still to do", f"={len(rows)}-B17")]:
        g.append(r)
    for row in g.iter_rows():
        for c in row:
            c.font, c.alignment = (bold if c.row in (6, 11, 16) else font), Alignment(vertical="top", horizontal="left", wrap_text=c.row >= 6)
    g["A1"].font = Font(name="Arial", size=14, bold=True)
    for k, w in {"A": 30, "B": 62, "C": 14}.items():
        g.column_dimensions[k].width = w
    s = wb.create_sheet("Answers")
    s.append(HEAD)
    for n, (k, q) in enumerate(rows, 1):
        s.append((n, *A[k][q][:3], None, None))
        s.row_dimensions[n + 1].height = 15 * max(1, -(-len(A[k][q][0]) // 48), -(-len(A[k][q][2]) // 48), -(-len(A[k][q][1]) // 24)) + 6
    for row in s.iter_rows():
        for c in row:
            c.font, c.alignment, c.border = (bold if c.row == 1 else font), wrap, line
            if c.row > 1 and c.column in (2, 3, 4):
                c.data_type = "s"                                          # an answer that starts with "=" stays text
            if c.column == 5:
                c.fill = PatternFill("solid", start_color="FFF2CC")
    for k, w in {"A": 6, "B": 52, "C": 27, "D": 52, "E": 13, "F": 26}.items():
        s.column_dimensions[k].width = w
    d = DataValidation(type="list", formula1=f'"{",".join(MARKS)}"', allow_blank=True, showErrorMessage=True, errorTitle="Mark", error="Choose correct, wrong or unsure")
    s.add_data_validation(d)
    d.add(f"E2:E{last}")
    for m, c in zip(MARKS, ("C6E0B4", "F8CBAD", "D9D9D9")):
        s.conditional_formatting.add(f"E2:E{last}", CellIsRule(operator="equal", formula=[f'"{m}"'], fill=PatternFill("solid", bgColor=c)))
    s.freeze_panes = "B2"
    s.print_title_rows, s.page_setup.orientation, s.page_setup.fitToWidth, s.page_setup.fitToHeight, s.sheet_properties.pageSetUpPr.fitToPage = "1:1", "landscape", 1, 0, True
    g.page_setup.orientation, g.page_setup.fitToWidth, g.page_setup.fitToHeight, g.sheet_properties.pageSetUpPr.fitToPage = "landscape", 1, 1, True
    wb.save(SHEET)


def score(A: dict, rows: list, marks: list[str]) -> list[str]:
    em = {k: np.array([x[3] for x in A[k].values()]) for k in KINDS}
    rng, L, ends = np.random.default_rng(0), [], {}
    for name, good in (("unsure counts as wrong", ("correct",)), ("unsure counts as correct", ("correct", "unsure"))):
        ok = {(k, r): np.array([float(m in good) for (kk, q), m in zip(rows, marks) if kk == k and A[k][q][3] == r]) for k in KINDS for r in (0.0, 1.0)}
        value = lambda e, w, r: 100 * (e * r + (1 - e) * w)
        point = {k: value(em[k].mean(), ok[k, 0.0].mean(), ok[k, 1.0].mean()) for k in KINDS}
        draws = []
        for _ in range(10000):
            i = rng.integers(0, len(em["plain"]), len(em["plain"]))         # the same questions for both prompts
            again = lambda v: v[rng.integers(0, len(v), len(v))].mean()
            draws.append([value(em[k][i].mean(), again(ok[k, 0.0]), again(ok[k, 1.0])) for k in KINDS])
        d = np.array(draws)
        lo, hi = np.percentile(d[:, 1] - d[:, 0], [2.5, 97.5])
        ends[name] = lo, hi
        L.append(f"| {name} | " + " | ".join(f"{100 * em[k].mean():.1f} -> {point[k]:.1f}" for k in KINDS) + " | " + " | ".join(f"{100 * ok[k, 0.0].mean():.0f}% of {len(ok[k, 0.0])}" for k in KINDS) + f" | {P.fmt((point['agent'] - point['plain'], lo, hi))} |")
    lo, hi = ends["unsure counts as wrong"]
    return ["# Hand check of 100 answers", "", "First study, plain RAG's evidence, 1,500 questions. EM -> accuracy corrected by hand.", "", "| | plain prompt | agent's prompt | 'wrong' answers that are correct, plain | the same, agent's | agent's prompt minus plain, corrected |", "|---|---|---|---|---|---|", *L, "",
            f"**{'REAL GAIN' if lo > 0 else 'REAL LOSS' if hi < 0 else 'NO REAL GAIN SHOWN'}** (EM alone: {P.fmt(R.boot(em['agent'] - em['plain']))})", f"answers marked unsure: {marks.count('unsure')}; 'right' answers marked not correct: {sum(A[k][q][3] == 1 and m != 'correct' for (k, q), m in zip(rows, marks))} of {2 * RIGHT}", "Rules: reports/HAND_CHECK_RULES.md"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", type=Path, help="the marked sheet")
    a = ap.parse_args()
    A = answers()
    if not a.score:
        if SHEET.exists():
            raise SystemExit(f"[FAIL] {SHEET} exists already; your marks would be lost. Move it first.")
        rows = draw(A)
        write(A, rows)
        KEY.write_text(json.dumps(rows), encoding="utf-8")
        print(f"-> {SHEET}")
        return 0
    from openpyxl import load_workbook
    rows = [tuple(x) for x in json.loads(KEY.read_text(encoding="utf-8"))]
    got = list(load_workbook(a.score, data_only=True)["Answers"].iter_rows(min_row=2, max_row=len(rows) + 1, max_col=5, values_only=True))
    marks = [str(x[4] or "").strip().lower() for x in got]
    if [x[1] for x in got] != [A[k][q][0] for k, q in rows]:
        raise SystemExit("[FAIL] the rows are not in their first order; sort the sheet by 'No.' and save it")
    if missing := [x[0] for x, m in zip(got, marks) if m not in MARKS]:
        raise SystemExit(f"[FAIL] no valid mark in rows {missing}")
    L = score(A, rows, marks)
    f = R.REPORTS / "HAND_CHECK.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L) + f"\n\n-> reports/{f.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
