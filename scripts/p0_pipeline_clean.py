#!/usr/bin/env python3
"""P0.3: clean (fault-free) accuracy of the 3-specialist + arbiter pipeline, determinism, and relevance behaviour.

Uses the first N inference queries (file order, NOT conditioned on single-pass correctness, so the accuracy is unbiased).
Joins the closed-book control from P0.2 to build the pipeline's evidence-dependent frame.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import resolve_model  # noqa: E402
from rsets.data import evidence_texts, load_multihoprag  # noqa: E402
from rsets.llm import CachedLLM, OllamaLLM  # noqa: E402
from rsets.pipeline import assign_slices, distractor_pool, is_none, load_cfg, run_pipeline  # noqa: E402
from rsets.scoring import entity_correct  # noqa: E402

import yaml  # noqa: E402


def qid(q: dict) -> str:
    return hashlib.sha1(q["query"].encode("utf-8")).hexdigest()[:10]


def rate(xs):
    xs = list(xs)
    return round(sum(xs) / len(xs), 4) if xs else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw-dir", default=str(ROOT / "data" / "raw" / "multihoprag"))
    ap.add_argument("--limit", type=int, default=150)
    ap.add_argument("--determinism-n", type=int, default=5, help="queries re-run twice WITHOUT the cache; 0 = skip")
    ap.add_argument("--num-ctx", type=int, default=4096)
    a = ap.parse_args()

    cfg, raw_cfg = load_cfg(ROOT / "configs" / "pipeline.yaml")
    gate = raw_cfg["gate_pipeline_clean_accuracy_min"]
    thr = yaml.safe_load((ROOT / "configs" / "scoring.yaml").read_text())["entity"]["threshold"]
    rows_p = ROOT / "results" / "tables" / "p0_2_rows.jsonl"
    if not rows_p.exists():
        print("[FAIL] run scripts/p0_clean_accuracy.py first (closed-book control missing)")
        return 2
    closed = {}
    with rows_p.open("r", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            closed[r["qid"]] = (r["correct_closed"], r["correct_evidence"])

    tag = resolve_model(a.model)
    inner = OllamaLLM(tag, host=a.host, options={"num_ctx": a.num_ctx})
    try:
        ok = inner.has_model()
    except Exception as e:
        print(f"[FAIL] Ollama not reachable: {e!r}")
        return 2
    if not ok:
        print(f"[FAIL] model missing -> ollama pull {tag}")
        return 2
    llm = CachedLLM(inner, ROOT / "results" / "cache")

    queries, _ = load_multihoprag(a.raw_dir)
    pool = distractor_pool(queries)
    inf = [q for q in queries if q.get("question_type") == "inference_query" and evidence_texts(q)]
    if a.limit:
        inf = inf[: a.limit]

    def run_one(client, q):
        sl = assign_slices(qid(q), evidence_texts(q), q["answer"], pool, cfg)
        return sl, run_pipeline(client, q["query"], [[u.text for u in s] for s in sl], cfg)

    det_ok, det_n = True, min(a.determinism_n, len(inf))
    for q in inf[:det_n]:
        _, r1 = run_one(inner, q)
        _, r2 = run_one(inner, q)
        det_ok &= (r1 == r2)
    if det_n:
        print(f"determinism (uncached, {det_n} queries x2): {'PASS' if det_ok else 'FAIL'}")

    rows, t0 = [], time.perf_counter()
    for i, q in enumerate(inf, 1):
        sl, res = run_one(llm, q)
        ok_p = entity_correct(res.answer, q["answer"], thr)
        cb_ok, sp_ok = closed.get(qid(q), (None, None))
        rows.append({"qid": qid(q), "question": q["query"], "gold": q["answer"], "answer": res.answer,
                     "findings": list(res.findings), "correct_pipeline": ok_p, "correct_closed": cb_ok,
                     "correct_single_pass": sp_ok,
                     "slice_has_gold": [any(u.role == "gold" for u in s) for s in sl],
                     "slice_uids": [[u.uid for u in s] for s in sl]})
        if i % 25 == 0 or i == len(inf):
            print(f"  {i}/{len(inf)}  {time.perf_counter() - t0:.0f}s  cache hits={llm.hits} misses={llm.misses}", flush=True)

    gold_slices = [(h, is_none(f)) for r in rows for h, f in zip(r["slice_has_gold"], r["findings"])]
    summ = {"model": tag, "ollama_version": inner.version(), "options": inner.options, "pipeline_cfg": raw_cfg,
            "n": len(rows), "acc_pipeline": rate(r["correct_pipeline"] for r in rows),
            "acc_single_pass_same_queries": rate(r["correct_single_pass"] for r in rows if r["correct_single_pass"] is not None),
            "acc_closed_book_same_queries": rate(r["correct_closed"] for r in rows if r["correct_closed"] is not None),
            "pipeline_evidence_dependent_n": sum(1 for r in rows if r["correct_pipeline"] and r["correct_closed"] is False),
            "pipeline_evidence_dependent_frac": rate(1 if (r["correct_pipeline"] and r["correct_closed"] is False) else 0 for r in rows),
            "P_NONE_given_slice_has_gold": rate(n for h, n in gold_slices if h),
            "P_NONE_given_slice_distractors_only": rate(n for h, n in gold_slices if not h),
            "determinism_uncached": bool(det_ok) if det_n else None, "gate_min": gate}
    summ["gate_pass"] = summ["acc_pipeline"] is not None and summ["acc_pipeline"] >= gate   # accuracy only; determinism is quantified by p0_determinism.py

    out = ROOT / "results" / "tables"
    out.mkdir(parents=True, exist_ok=True)
    (out / "p0_3_pipeline_clean.json").write_text(json.dumps(summ, indent=2))
    with (out / "p0_3_rows.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    frame = ROOT / "data" / "processed" / "p0_pipeline_frame.json"
    frame.write_text(json.dumps([{"qid": r["qid"], "pipeline_correct": r["correct_pipeline"],
                                  "evidence_dependent": bool(r["correct_pipeline"] and r["correct_closed"] is False)} for r in rows]))
    print("\n" + json.dumps({k: v for k, v in summ.items() if k not in ("options", "pipeline_cfg")}, indent=2))
    print(f"\n[{'PASS' if summ['gate_pass'] else 'FAIL'}] pipeline accuracy {summ['acc_pipeline']} vs gate {gate}")
    if det_n:
        print(f"[{'PASS' if det_ok else 'WARN'}] strict uncached repeat identical on {det_n} queries -> quantify with scripts\\p0_determinism.py")
    print("outputs -> results/tables/p0_3_*.json|jsonl, data/processed/p0_pipeline_frame.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
