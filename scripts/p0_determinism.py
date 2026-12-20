#!/usr/bin/env python3
"""P0.3b: quantify run-to-run variation of the pipeline (v2) when the cache is bypassed (same inputs, repeated)."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.data import evidence_texts, load_multihoprag, query_id  # noqa: E402
from rsets.llm import OllamaLLM  # noqa: E402
from rsets.pipeline import PIPELINE_VERSION, article_key, assign_slices, distractor_pool, load_cfg, run_pipeline  # noqa: E402
from rsets.stats import wilson  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw-dir", default=str(ROOT / "data" / "raw" / "multihoprag"))
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--num-ctx", type=int, default=4096)
    a = ap.parse_args()
    tag = resolve_model(a.model)
    cfg, _ = load_cfg(ROOT / "configs" / "pipeline.yaml")
    llm = OllamaLLM(tag, host=a.host, options={"num_ctx": a.num_ctx})
    try:
        ok = llm.has_model()
    except Exception as e:
        print(f"[FAIL] Ollama not reachable: {e!r}")
        return 2
    if not ok:
        print(f"[FAIL] model missing -> ollama pull {tag}")
        return 2
    queries, _ = load_multihoprag(a.raw_dir)
    pool = distractor_pool(queries)
    inf = [q for q in queries if q.get("question_type") == "inference_query" and evidence_texts(q)][: a.n]

    runs, t0 = [], time.perf_counter()
    for rep in range(a.reps):
        cur = []
        for q in inf:
            ev = [e for e in q["evidence_list"] if e.get("fact")]
            sl = assign_slices(query_id(q), [e["fact"] for e in ev], q["answer"], pool, cfg, gold_articles=[article_key(e) for e in ev])
            r = run_pipeline(llm, q["query"], [[u.text for u in s] for s in sl], cfg)
            cur.append((r.answer, r.findings))
        runs.append(cur)
        print(f"  rep {rep + 1}/{a.reps} done  {time.perf_counter() - t0:.0f}s", flush=True)

    elapsed, n = time.perf_counter() - t0, len(inf)
    ans_same = [len({runs[r][i][0] for r in range(a.reps)}) == 1 for i in range(n)]
    full_same = [len({runs[r][i] for r in range(a.reps)}) == 1 for i in range(n)]
    f_total = f_same = 0
    for i in range(n):
        for s in range(cfg.n_specialists):
            f_total += 1
            f_same += len({runs[r][i][1][s] for r in range(a.reps)}) == 1
    diverged = [i for i in range(n) if not full_same[i]]
    examples = []
    for i in diverged:
        for s in range(cfg.n_specialists):
            vs = sorted({runs[r][i][1][s] for r in range(a.reps)})
            if len(vs) > 1 and len(examples) < 20:
                examples.append({"query_index": i, "specialist": s, "variants": [v[:240] for v in vs[:3]], "answers": sorted({runs[r][i][0] for r in range(a.reps)})})
    ps = [m for m in llm.ps() if m.get("name", "").startswith(tag)]
    n_dis = n - sum(ans_same)
    res = {"model": tag, "digest": llm.digest(), "ollama_version": llm.version(), "pipeline_version": PIPELINE_VERSION, "options": llm.options,
           "n": n, "reps": a.reps, "answer_agreement": round(sum(ans_same) / n, 4) if n else None, "finding_agreement": round(f_same / f_total, 4) if f_total else None,
           "full_agreement": round(sum(full_same) / n, 4) if n else None, "diverged_queries": len(diverged),
           "diverged_with_different_answer": sum(not ans_same[i] for i in diverged), "seconds_per_pipeline_run": round(elapsed / max(1, n * a.reps), 2),
           "answer_disagreement_wilson95": [round(x, 4) for x in wilson(n_dis, n)], "examples": examples,
           "gpu_resident_fraction": round(ps[0]["size_vram"] / ps[0]["size"], 3) if ps and ps[0].get("size") else None}
    out = ROOT / "results" / "tables" / f"p0_3_determinism_{model_slug(tag)}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2))
    print(json.dumps({k: v for k, v in res.items() if k != "examples"}, indent=2))
    print(f"details -> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
