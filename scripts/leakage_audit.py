#!/usr/bin/env python3
"""Fault-validity audit, no model calls. (1) Over every eligible MuSiQue 3-hop question: does the clean hop answer survive a one-paragraph edit?
(2) Over runs already on disk: why was a single hop fault absorbed? (3) How many Stage D questions are independent?      python scripts\\leakage_audit.py"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.branch import _pat, exposure, kind  # noqa: E402
from rsets.musique import hop_info, load_musique, pool  # noqa: E402

TABLES = ROOT / "results" / "tables"


def rows(name: str) -> list[dict]:
    p = TABLES / name
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw" / "musique" / "musique_ans_v1.0_dev.jsonl"))
    a = ap.parse_args()
    qs = {q["id"]: q for q in load_musique(a.raw)}
    E = [(q, hop_info(q)[0]) for q in qs.values() if hop_info(q)[0]]
    L = ["# LEAKAGE AUDIT (no model calls)", "", f"## 1. Pool leakage, all {len(E)} eligible 3-hop questions", "",
         "| hop | clean answer named in another paragraph | named in the next hop's paragraph | still in the edited paragraph's title |", "|---|---|---|---|"]
    for h in (1, 2, 3):
        c = Counter()
        for q, info in E:
            x, pat = info[h - 1], _pat(info[h - 1]["answer"])
            for p in pool(q):
                full = bool(pat.search(p["title"] + " " + p["text"]))
                c["other", q["id"]] |= int(p["idx"] != x["idx"] and full)
                c["title", q["id"]] |= int(p["idx"] == x["idx"] and bool(pat.search(p["title"])))
                c["next", q["id"]] |= int(h < 3 and p["idx"] == info[h]["idx"] and full) if h < 3 else 0
        s = {k: sum(v for (m, _), v in c.items() if m == k) / len(E) for k in ("other", "next", "title")}
        L.append(f"| {h} | {s['other']:.2f} | {s['next']:.2f} | {s['title']:.2f} |" if h < 3 else f"| {h} | {s['other']:.2f} | - | {s['title']:.2f} |")
    L += ["", "## 2. Why single hop faults were absorbed", ""]
    for label, recs in (("Stage C, fresh mode (needs a stage_c.py rerun after the leakage kit; cached)", [(r["qid"], h, x["read"], x["correct"]) for r in rows("stage_c_cases_qwen2.5_7b__fresh.jsonl") for h, x in ((int(k), v) for k, v in r["hops"].items()) if "read" in x]),
                        ("C1, legacy warm mode (pilot evidence)", [(r["qid"], r["config"][0], r["outcomes"][""]["read"], r["outcomes"][""]["correct"]) for r in rows("c1_enum_qwen2.5_7b.jsonl") if len(r["config"]) == 1])):
        c = Counter()
        for qid, h, read, ok in recs:
            if qid in qs and ok:
                x = hop_info(qs[qid])[0][h - 1]
                c[h, exposure(x["idx"], x["answer"], {p["idx"]: p for p in pool(qs[qid])}, read)] += 1
        L += [f"### {label}", "", "| hop | absorbed | edited paragraph never read | clean answer in another read paragraph | neither |", "|---|---|---|---|---|"]
        L += [f"| {h} | {sum(c[h, k] for k in ('unexposed', 'leak', 'exposed'))} | {c[h, 'unexposed']} | {c[h, 'leak']} | {c[h, 'exposed']} |" for h in (1, 2, 3)] + [""]
    L += ["## 3. Stage D independence and swap types", "", "| file | questions | distinct final-hop facts | swap kind differs from the answer kind |", "|---|---|---|---|"]
    for f in sorted(TABLES.glob("stage_d_enum_*.jsonl")):
        R = rows(f.name)
        mis = sum(kind(hop_info(qs[r["qid"]])[0][r.get("hop", 3) - 1]["answer"]) != kind(r["swap"]) for r in R if r["qid"] in qs)
        L.append(f"| {f.name} | {len(R)} | {len({r['qid'].split('_')[-1] for r in R})} | {mis}/{sum(r['qid'] in qs for r in R)} |")
    md = "\n".join(L) + "\n"
    (ROOT / "reports" / "LEAKAGE_AUDIT.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
