#!/usr/bin/env python3
"""P0.3: clean (fault-free) accuracy of the 3-specialist + arbiter pipeline (v2), relevance behaviour and a leak audit.

Uses the first N inference queries (file order). Correctness is ALWAYS recomputed from stored predictions with the current scorer
(no stored flag is trusted), and the closed-book control comes from the P0.2 predictions of the same model.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.data import evidence_texts, load_multihoprag, query_id  # noqa: E402
from rsets.llm import CachedLLM, OllamaLLM  # noqa: E402
from rsets.pipeline import PIPELINE_VERSION, article_key, assign_slices, distractor_pool, is_none, leak_violations, load_cfg, run_pipeline  # noqa: E402
from rsets.scoring import SCORER_VERSION, entity_correct  # noqa: E402


def rate(xs):
    xs = list(xs)
    return round(sum(xs) / len(xs), 4) if xs else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw-dir", default=str(ROOT / "data" / "raw" / "multihoprag"))
    ap.add_argument("--limit", type=int, default=300)
    ap.add_argument("--num-ctx", type=int, default=4096)
    a = ap.parse_args()

    cfg, raw_cfg = load_cfg(ROOT / "configs" / "pipeline.yaml")
    gate = raw_cfg["gate_pipeline_clean_accuracy_min"]
    thr = yaml.safe_load((ROOT / "configs" / "scoring.yaml").read_text())["entity"]["threshold"]
    tag = resolve_model(a.model)
    slug = model_slug(tag)
    rows_p = ROOT / "results" / "tables" / f"p0_2_rows_{slug}.jsonl"
    if not rows_p.exists():
        print(f"[FAIL] run scripts/p0_clean_accuracy.py --model {a.model} first (closed-book control missing)")
        return 2
    p2 = {}
    for line in rows_p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            p2[r["qid"]] = (entity_correct(r["pred_closed"], r["gold"], thr), entity_correct(r["pred_evidence"], r["gold"], thr))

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
    article_of = {f.norm: f.article for f in pool}
    inf = [q for q in queries if q.get("question_type") == "inference_query" and evidence_texts(q)]
    if a.limit:
        inf = inf[: a.limit]

    rows, leaks, t0 = [], 0, time.perf_counter()
    for i, q in enumerate(inf, 1):
        ev = [e for e in q["evidence_list"] if e.get("fact")]
        facts, arts, qid = [e["fact"] for e in ev], [article_key(e) for e in ev], query_id(q)
        sl = assign_slices(qid, facts, q["answer"], pool, cfg, gold_articles=arts)
        leaks += len(leak_violations([{"uid": u.uid, "role": u.role, "clean": u.text} for s in sl for u in s], q["answer"], facts, arts, [], cfg, article_of))
        res = run_pipeline(llm, q["query"], [[u.text for u in s] for s in sl], cfg)
        cb_ok, sp_ok = p2.get(qid, (None, None))
        rows.append({"qid": qid, "question": q["query"], "gold": q["answer"], "answer": res.answer, "findings": list(res.findings),
                     "correct_pipeline": entity_correct(res.answer, q["answer"], thr), "closed_book_correct": cb_ok, "single_pass_correct": sp_ok,
                     "slice_has_gold": [any(u.role == "gold" for u in s) for s in sl], "slice_uids": [[u.uid for u in s] for s in sl]})
        if i % 25 == 0 or i == len(inf):
            print(f"  {i}/{len(inf)}  {time.perf_counter() - t0:.0f}s  cache hits={llm.hits} misses={llm.misses}", flush=True)

    gold_slices = [(h, is_none(f)) for r in rows for h, f in zip(r["slice_has_gold"], r["findings"])]
    dep = [r for r in rows if r["correct_pipeline"] and r["closed_book_correct"] is False]
    summ = {"model": tag, "digest": inner.digest(), "ollama_version": inner.version(), "scorer_version": SCORER_VERSION,
            "pipeline_version": PIPELINE_VERSION, "options": inner.options, "pipeline_cfg": raw_cfg, "n": len(rows),
            "acc_pipeline": rate(r["correct_pipeline"] for r in rows),
            "acc_single_pass_same_queries": rate(r["single_pass_correct"] for r in rows if r["single_pass_correct"] is not None),
            "acc_closed_book_same_queries": rate(r["closed_book_correct"] for r in rows if r["closed_book_correct"] is not None),
            "pipeline_evidence_dependent_n": len(dep), "pipeline_evidence_dependent_frac": round(len(dep) / len(rows), 4) if rows else None,
            "P_NONE_given_slice_has_gold": rate(n for h, n in gold_slices if h), "P_NONE_given_slice_distractors_only": rate(n for h, n in gold_slices if not h),
            "leak_violations": leaks, "gate_min": gate}
    summ["gate_pass"] = summ["acc_pipeline"] is not None and summ["acc_pipeline"] >= gate and leaks == 0

    out = ROOT / "results" / "tables"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"p0_3_pipeline_clean_{slug}.json").write_text(json.dumps(summ, indent=2))
    with (out / f"p0_3_rows_{slug}.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    frame = ROOT / "data" / "processed" / f"p0_pipeline_frame_{slug}.json"
    frame.parent.mkdir(parents=True, exist_ok=True)
    frame.write_text(json.dumps([{"qid": r["qid"], "pipeline_correct": r["correct_pipeline"],
                                  "evidence_dependent": bool(r["correct_pipeline"] and r["closed_book_correct"] is False)} for r in rows]))
    print("\n" + json.dumps({k: v for k, v in summ.items() if k not in ("options", "pipeline_cfg", "digest")}, indent=2))
    print(f"\n[{'PASS' if summ['gate_pass'] else 'FAIL'}] pipeline accuracy {summ['acc_pipeline']} vs gate {gate}; leak violations {leaks} (must be 0)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
