#!/usr/bin/env python3
"""Stage C (docs/STAGE_CD_SPEC.md): single-fault MuSiQue 3-hop agentic RAG in FRESH (certified) mode; published diagnoser families vs the injected hop. Resumable via the LLM cache.
python scripts\\stage_c.py --model primary --n 150      (about 3-4 hours; Ollama must stay up)"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.agent_rag import AGENT_VERSION, closed_book, run_agent  # noqa: E402
from rsets.c1 import build_faults, correct  # noqa: E402
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.diagnosers import coverage, judge_aao, judge_bin, judge_sbs, probe_frozen, probe_regen, render_trace  # noqa: E402
from rsets.llm import make_llm  # noqa: E402
from rsets.musique import gold_answers, hop_info, load_musique, pool, sha256  # noqa: E402
from rsets.stats import wilson  # noqa: E402

METHODS = ["coverage", "judge_aao", "judge_sbs", "judge_bin", "probe_frozen_b3", "probe_frozen_b2", "probe_regen_b3", "probe_regen_b2"]


def faulty_pool(base: list[dict], info: list[dict], faults: dict, hops: set) -> list[dict]:
    ps = [dict(p) for p in base]
    for h in hops:
        for p in ps:
            if p["idx"] == info[h - 1]["idx"]:
                p["text"] = faults[h][0]
    return ps


def case(llm, q: dict, others: list[str], seed: int):
    """-> (record, reason). record: per-hop single-fault outcome, and diagnoser predictions for every FAILED hop."""
    info, why = hop_info(q)
    if info is None:
        return None, why
    if correct(closed_book(llm, q["question"]), q):
        return None, "closed_book_correct"
    base = pool(q)
    clean = run_agent(llm, q["question"], base)
    if not correct(clean["answer"], q):
        return None, "clean_wrong"
    faults, why = build_faults(q, info, others, seed)
    if faults is None:
        return None, why
    clean_text = {p["idx"]: p["text"] for p in base}
    runs: dict[frozenset, dict] = {}

    def run(corrupt: frozenset) -> dict:
        if corrupt not in runs:
            r = run_agent(llm, q["question"], faulty_pool(base, info, faults, set(corrupt)))
            runs[corrupt] = {**r, "correct": correct(r["answer"], q)}
        return runs[corrupt]

    gold = gold_answers(q)[0]
    hops = {}
    for h in (1, 2, 3):
        r = run(frozenset([h]))
        rec = {"correct": r["correct"], "read_injected": info[h - 1]["idx"] in r["read"], "read": r["read"], "answer": r["answer"], "n_search": sum(s["act"] == "search" for s in r["steps"])}
        if not r["correct"]:
            fp = faulty_pool(base, info, faults, {h})
            by_idx = {p["idx"]: p for p in fp}
            trace = render_trace(r["steps"], by_idx, r["answer"])
            read = [by_idx[i] for i in r["read"]]
            pred = {"coverage": coverage(info, r["read"]), "judge_aao": judge_aao(llm, q, gold, trace), "judge_sbs": judge_sbs(llm, q, gold, trace), "judge_bin": judge_bin(llm, q, gold, trace)}
            for b in (3, 2):
                pred[f"probe_frozen_b{b}"] = probe_frozen(llm, q, info, read, clean_text, budget=b)
                pred[f"probe_regen_b{b}"] = probe_regen(lambda hh: run(frozenset([h]) - {hh})["correct"], budget=b)
            rec["pred"] = pred
        hops[h] = rec
    return {"qid": q["id"], "hops": hops}, None


def summarize(records: list[dict]) -> dict:
    per = {}
    for h in (1, 2, 3):
        hs = [r["hops"][h] for r in records]
        failed = [x for x in hs if not x["correct"]]
        acc = {m: sum(x["pred"][m] == h for x in failed) for m in METHODS}
        per[h] = {"n": len(hs), "failed": len(failed), "absorbed": len(hs) - len(failed), "read_injected": sum(x["read_injected"] for x in hs), "hits": acc}
    return per


def render(per: dict, meta: dict, funnel: dict) -> str:
    L = ["# STAGE C REPORT (fresh mode; single fault; MuSiQue 3-hop; agent v%d)" % AGENT_VERSION, "", f"model {meta['model']} | sha256 {meta['sha'][:16]} | funnel {json.dumps(funnel)}", "",
         "recovery (absorbed share): " + "  ".join(f"hop {h}: {v['absorbed']}/{v['n']} = {v['absorbed'] / max(1, v['n']):.2f}" for h, v in per.items()) + "   [AgenticRAG-FP pooled recovery 0.71 / 0.70 / 0.27, different model and corruption site]", "",
         "exact-hop accuracy among FAILED cases (Wilson 95%). *b2 = earliest-first two-probe budget never tests hop 3 (censored, not zero).", "",
         "| method | " + " | ".join(f"hop {h} (n={per[h]['failed']})" for h in per) + " |", "|---|---|---|---|"]
    for m in METHODS:
        cells = []
        for h in per:
            k, n = per[h]["hits"][m], per[h]["failed"]
            lo, hi = wilson(k, n) if n else (0, 0)
            cells.append(f"{k / n:.2f} [{lo:.2f},{hi:.2f}]" if n else "n/a")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    cov = per
    c1 = (per[1]["failed"] and per[1]["hits"]["coverage"] / per[1]["failed"] >= 0.8) and all(per[h]["failed"] == 0 or per[h]["hits"]["coverage"] / per[h]["failed"] <= 0.2 for h in (2, 3))
    c2 = per[3]["failed"] >= 20
    c3 = all(per[h]["failed"] == 0 or per[h]["hits"][m] / per[h]["failed"] < 0.6 for h in (2, 3) for m in ("judge_aao", "judge_sbs", "judge_bin"))
    L += ["", f"C1 coverage hop-1 >= 0.80 and hops 2,3 <= 0.20 : {'PASS' if c1 else 'MISS'}", f"C2 >= 20 failed cases at hop 3 : {'PASS' if c2 else 'MISS (extend n; do not reinterpret)'}",
          f"C3 all judge variants < 0.60 at hops 2 and 3 : {'PASS' if c3 else 'MISS'}", "", "Misses are reported, not tuned. probe_regen is 1.00 BY CONSTRUCTION, not a result: with a single fault, restoring the injected hop reproduces the clean run, which every usable question already passed."]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw" / "musique" / "musique_ans_v1.0_dev.jsonl"))
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    tag = resolve_model(a.model)
    llm = make_llm(tag, a.host, {"num_ctx": 4096}, ROOT / "results" / "cache", "fresh")
    try:
        if not llm.inner.has_model():
            print(f"[FAIL] model missing -> ollama pull {tag}")
            return 2
    except Exception as e:
        print(f"[FAIL] Ollama not reachable: {e!r}")
        return 2
    qs = load_musique(a.raw)
    others = sorted({str(st["answer"]).strip() for q in qs for st in q.get("question_decomposition", []) if str(st["answer"]).strip()})
    elig = [q for q in qs if hop_info(q)[0] is not None]
    random.Random(a.seed).shuffle(elig)
    funnel, records, t0 = Counter({"eligible": len(elig)}), [], time.perf_counter()
    for i, q in enumerate(elig[:a.n], 1):
        rec, why = case(llm, q, others, a.seed)
        funnel[why or "usable"] += 1
        if rec:
            records.append(rec)
        if i % 5 == 0 or i == min(a.n, len(elig)):
            per = summarize(records) if records else {}
            fh = {h: v["failed"] for h, v in per.items()}
            print(f"  {i}/{a.n} usable={len(records)} failed/hop={fh}  {time.perf_counter() - t0:.0f}s  calls: hits={llm.hits} misses={llm.misses}", flush=True)
    if not records:
        print("[FAIL] no usable questions")
        return 1
    slug = model_slug(tag) + "__fresh"
    tb = ROOT / "results" / "tables" / f"stage_c_cases_{slug}.jsonl"
    tb.parent.mkdir(parents=True, exist_ok=True)
    tb.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8")
    md = render(summarize(records), {"model": tag, "sha": sha256(a.raw)}, dict(funnel))
    rp = ROOT / "reports" / f"STAGE_C_{slug}.md"
    rp.parent.mkdir(exist_ok=True)
    rp.write_text(md, encoding="utf-8")
    print("\n" + md + f"-> {tb.relative_to(ROOT)}  {rp.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
