#!/usr/bin/env python3
"""Format-gap audit of released RAG outputs (no model calls).
format gap = (EM_B - EM_A) - (contains_B - contains_A), paired by question. Near or below 0 when A and B are asked for answers the same way; clearly positive when B's prompt suits exact match better.
Also validates 'contains the gold answer' against published human judgments (EVOUNA, 2305.12421).
Needs data\\raw\\repro_2606_21553 (reproduce_ablation_paper.py --check) and these clones in refs\\ : starsuzi/Adaptive-RAG, VishalSaravanan02/Agentic-RAG, iai-group/sigir2026-metarag, wangcunxiang/QA-Eval.
python scripts\\format_gap_audit.py"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tarfile
from itertools import combinations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from reproduce_ablation_paper import em, load, norm  # noqa: E402

ADAPTIVE, LIVERPOOL, METARAG, HUMAN = "Adaptive-RAG", "Agentic-RAG", "sigir2026-metarag", "QA-Eval"
FLAG_LOW = -7.0          # rule fixed before the prompts of sigir2026-metarag were read


def exact(p: str, gold: list[str]) -> float:
    return max(em(p, g) for g in gold)


def contains(p: str, gold: list[str]) -> float:
    q = f" {norm(p)} "
    return max(float(bool(norm(g)) and f" {norm(g)} " in q) for g in gold)


def interval(d: np.ndarray, n: int = 10000) -> tuple[float, float, float]:
    m = 100 * d[np.random.default_rng(0).integers(0, len(d), (n, len(d)))].mean(1) if len(d) <= 1500 else 100 * np.array([d[i].mean() for i in np.random.default_rng(0).integers(0, len(d), (n // 4, len(d)))])
    return 100 * d.mean(), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def compare(name: str, prompts: str, a: dict, b: dict, gold: dict) -> dict:
    ids = [q for q in gold if q in a and q in b]
    ea, eb, ca, cb = (np.array([f(p[q], gold[q]) for q in ids]) for f, p in ((exact, a), (exact, b), (contains, a), (contains, b)))
    g, lo, hi = interval((eb - ea) - (cb - ca))
    return {"name": name, "prompts": prompts, "n": len(ids), "em": (100 * ea.mean(), 100 * eb.mean()), "contains": (100 * ca.mean(), 100 * cb.mean()), "gap": (g, lo, hi), "flag": lo > 0 or hi < FLAG_LOW}


def strip_cot(a) -> str:
    a = (a if isinstance(a, str) else (a[0] if a else "")).strip().strip('"')
    m = re.match(r".* answer is:? (.*)\.?", a)
    return (m.group(1) if m else a).rstrip(".")


def ablation_paper() -> list[dict]:
    d = {s: load(s) for s in ("baseline", "full", "hybrid", "steps_1", "steps_2")}
    gold = {q: [x["gold"]] for q, x in d["full"].items()}
    p = {s: {q: x["pred"] for q, x in v.items()} for s, v in d.items()}
    return ([compare(f"2606.21553 plain -> {s}", "different", p["baseline"], p[s], gold) for s in ("full", "hybrid", "steps_1")]
            + [compare(f"2606.21553 {a} -> {b}", "same", p[a], p[b], gold) for a, b in (("steps_1", "steps_2"), ("full", "hybrid"))])


def liverpool(refs: Path) -> list[dict]:
    d = {s: {x["question_id"]: x for x in map(json.loads, (refs / LIVERPOOL / "results" / f"{s}_eval.jsonl").read_text(encoding="utf-8").splitlines())} for s in ("baseline_a", "baseline_b", "ablation_1", "main_system")}
    gold = {q: [x["gold_answer"]] for q, x in d["baseline_a"].items()}
    p = {s: {q: x["final_answer"] or "" for q, x in v.items()} for s, v in d.items()}
    return [compare(f"Liverpool single -> {s}", "same", p["baseline_a"], p[s], gold) for s in ("baseline_b", "ablation_1", "main_system")]


def adaptive(refs: Path) -> list[dict]:
    out, files = [], {}
    with tarfile.open(refs / ADAPTIVE / "predictions.tar.gz") as t:
        for m in t:
            if re.search(r"predictions/test/(oner|ircot)_qa_.*/(prediction|ground_truth)__.*_subsampled\.json$", m.name):
                files[m.name] = json.load(t.extractfile(m))
    for model in ("gpt", "flan_t5_xl", "flan_t5_xxl"):
        for ds in ("hotpotqa", "2wikimultihopqa", "musique"):
            get = lambda s, kind: next(v for k, v in files.items() if f"/test/{s}_qa_{model}_{ds}____" in k and f"/{kind}__" in k)
            gold = {q: (v if isinstance(v, list) else [v]) for q, v in get("oner", "ground_truth").items()}
            p = {s: {q: strip_cot(a) for q, a in get(s, "prediction").items()} for s in ("oner", "ircot")}
            out.append(compare(f"Adaptive-RAG {model} {ds} single -> multi", "same", p["oner"], p["ircot"], gold))
    return out


def metarag(refs: Path) -> list[dict]:
    def text(method: str, a: str | None) -> str:
        a = a or ""
        if method == "metarag":
            m = re.search(r'"answer"\s*:\s*"?(.*?)"?\s*\}', a, re.S)
            return m.group(1) if m else a
        for k in ("Final answer:", "So the final answer is:"):
            a = a.split(k)[-1].strip() if k in a else a
        return a

    out = []
    for ds in ("hotpotqa", "2wiki"):
        seen, p, gold = {}, {}, {}
        for m in ("standard_rag", "standard_prompting", "cot", "react", "self-ask", "flare", "ircot", "reflexion", "metarag"):
            raw = json.loads((refs / METARAG / "results" / "rq1_reproducibility" / ds / m / "output.json").read_text(encoding="utf-8"))
            ans = {x["question"]: text(m, x["final_answer"]) for x in raw}
            key = json.dumps(sorted(ans.items()))
            if key in seen:
                print(f"note: {ds} {m} has the same answers as {seen[key]} in the release; counted once")
                continue
            seen[key], p[m], gold = m, ans, {x["question"]: [x["answer"]] for x in raw}
        out += [compare(f"SIGIR-26 {ds} standard_rag -> {m}", "different", p["standard_rag"], v, gold) for m, v in p.items() if m != "standard_rag"]
    return out


def human(refs: Path) -> str:
    systems = ("fid", "gpt35", "chatgpt", "gpt4", "newbing")
    L = ["| data | system | n | words | humans | exact match | contains | contains: precision | recall |", "|---|---|---|---|---|---|---|---|---|"]
    wrong = {"EM": 0, "contains": 0}
    for ds in ("NQ", "TQ"):
        data = [x for x in json.loads((refs / HUMAN / "EVOUNA" / f"{ds}.json").read_text(encoding="utf-8")) if not x.get("improper")]
        t = {}
        for s in systems:
            r = [(x[f"answer_{s}"], [g.strip() for g in x["golden_answer"].split("/")], bool(x[f"judge_{s}"])) for x in data if x.get(f"judge_{s}") is not None and x.get(f"answer_{s}") is not None]
            h, e, c = np.array([j for *_, j in r], float), np.array([exact(a, g) for a, g, _ in r]), np.array([contains(a, g) for a, g, _ in r])
            t[s] = {"h": h.mean(), "EM": e.mean(), "contains": c.mean()}
            L.append(f"| {ds} | {s} | {len(r)} | {np.mean([len(a.split()) for a, *_ in r]):.0f} | {100 * h.mean():.1f} | {100 * e.mean():.1f} | {100 * c.mean():.1f} | {h[c == 1].mean():.3f} | {c[h == 1].mean():.3f} |")
        for a, b in combinations(systems, 2):
            for k in wrong:
                wrong[k] += int(np.sign(t[b][k] - t[a][k]) != np.sign(t[b]["h"] - t[a]["h"]))
    return "\n".join(L) + f"\n\nsystem pairs ranked against the humans: exact match {wrong['EM']}/20, contains {wrong['contains']}/20\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refs", default=str(ROOT / "refs"))
    refs = Path(ap.parse_args().refs)
    missing = [r for r in (ADAPTIVE, LIVERPOOL, METARAG, HUMAN) if not (refs / r).exists()]
    if missing:
        print("[FAIL] clone these into refs first:", ", ".join(missing))
        return 2
    rows = ablation_paper() + liverpool(refs) + adaptive(refs) + metarag(refs)
    L = ["# FORMAT-GAP AUDIT (released outputs, no model calls)", "", "| comparison | answer prompts | n | EM | contains | format gap [95%] | flagged |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r['name']} | {r['prompts']} | {r['n']} | {r['em'][0]:.1f} -> {r['em'][1]:.1f} | {r['contains'][0]:.1f} -> {r['contains'][1]:.1f} | {r['gap'][0]:+.1f} [{r['gap'][1]:.1f}, {r['gap'][2]:.1f}] | {'yes' if r['flag'] else 'no'} |" for r in rows]
    for k in ("same", "different"):
        x = [r for r in rows if r["prompts"] == k]
        L.append(f"\n{k} prompts: {len(x)} comparisons, format gap {min(r['gap'][0] for r in x):+.1f} to {max(r['gap'][0] for r in x):+.1f}, flagged {sum(r['flag'] for r in x)}/{len(x)}")
    L += ["", "The flag rule was fixed after seeing the 'same' rows and 2606.21553, and before reading the prompts behind the SIGIR-26 rows. Only the SIGIR-26 rows are a blind test.", "", "## Is 'contains' a fair stand-in for correct? Published human judgments (EVOUNA)", "", human(refs)]
    md = "\n".join(L)
    (ROOT / "reports" / "FORMAT_GAP_AUDIT.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
