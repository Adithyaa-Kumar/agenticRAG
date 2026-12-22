#!/usr/bin/env python3
"""P0.4-P0.5: build fault bundles (D0/D1/D2) for a seeded random, gold-capped sample of evidence-dependent queries.

Funnel: inference query -> closed-book wrong -> not conjunctive -> exactly one answer-bearing fact -> typable gold -> swap entity -> admissible
distractors -> valid paraphrased copies for ALL tiers. Every distractor of every bundle is re-audited for leaks; any violation aborts the bundle.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.bundles import BuildCtx, bundle_from_plan, plan_query  # noqa: E402
from rsets.config import scale_bench, model_slug, resolve_model  # noqa: E402
from rsets.data import evidence_texts, load_multihoprag, norm, query_id  # noqa: E402
from rsets.entities import build_entity_stats, spacy_tagger, stub_tagger  # noqa: E402
from rsets.llm import CachedLLM, OllamaLLM  # noqa: E402
from rsets.nli import NLI, stub_entailer  # noqa: E402
from rsets.pipeline import PIPELINE_VERSION, distractor_pool, load_cfg  # noqa: E402
from rsets.repair_sets import evaluate_state  # noqa: E402
from rsets.scoring import SCORER_VERSION, entity_correct  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw-dir", default=str(ROOT / "data" / "raw" / "multihoprag"))
    ap.add_argument("--scale", default="pilot")
    ap.add_argument("--n-queries", type=int, default=0, help="override the scale's query count")
    ap.add_argument("--nli-path", default=str(ROOT / "models" / "hf" / "nli-deberta-v3-base"))
    ap.add_argument("--num-ctx", type=int, default=4096)
    a = ap.parse_args()
    stub = os.environ.get("RSETS_STUB") == "1"

    bench = scale_bench(yaml.safe_load((ROOT / "configs" / "bench.yaml").read_text()), a.scale)
    cfg, _ = load_cfg(ROOT / "configs" / "pipeline.yaml")
    thr = yaml.safe_load((ROOT / "configs" / "scoring.yaml").read_text())["entity"]["threshold"]
    n_target = a.n_queries or bench["scales"][a.scale]["n_queries"]
    tag = resolve_model(a.model)
    slug = model_slug(tag)

    rows_p = ROOT / "results" / "tables" / f"p0_2_rows_{slug}.jsonl"
    if not rows_p.exists():
        print(f"[FAIL] {rows_p.name} missing -> run scripts/run_foundation.py --model {a.model} first")
        return 2
    closed_wrong = set()
    for line in rows_p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if not entity_correct(r["pred_closed"], r["gold"], thr):
                closed_wrong.add(r["qid"])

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
    texts = [f.text for f in pool]
    ent_p = ROOT / "data" / "processed" / ("entity_stats_stub.json" if stub else "entity_stats.json")
    if stub:
        tagger, spacy_v = stub_tagger, "stub"
    else:
        import spacy
        spacy_v = f"{spacy.__version__}/en_core_web_sm"
        tagger = None
    stats = None
    if ent_p.exists():
        cached = json.loads(ent_p.read_text(encoding="utf-8"))
        if cached.get("n_texts") == len(texts) and cached.get("tagger") == spacy_v:
            stats = cached["stats"]
    if stats is None:
        print(f"typing entities over {len(texts)} facts ({spacy_v}) ...", flush=True)
        stats = build_entity_stats(texts, tagger or spacy_tagger())
        ent_p.parent.mkdir(parents=True, exist_ok=True)
        ent_p.write_text(json.dumps({"n_texts": len(texts), "tagger": spacy_v, "stats": stats}))
    if stub:
        entail = stub_entailer
    else:
        nli = NLI(a.nli_path)
        nli.self_test()
        entail = nli
        print("NLI self-test passed")
    ctx = BuildCtx(cfg=cfg, bench=bench, pool=pool, stats=stats, llm=llm, entail=entail, article_of={f.norm: f.article for f in pool})

    inf = [q for q in queries if q.get("question_type") == "inference_query" and evidence_texts(q)]
    eligible = [q for q in inf if query_id(q) in closed_wrong]
    order = eligible[:]
    random.Random(f"{bench['seed']}:order").shuffle(order)
    cap = max(1, int(bench["per_gold_cap_frac"] * n_target))
    funnel = Counter({"inference_queries": len(inf), "closed_book_wrong": len(eligible)})
    per_gold, kept, bundles = Counter(), [], []
    for q in order:
        if len(kept) >= n_target:
            break
        g = norm(q["answer"])
        if per_gold[g] >= cap:
            funnel["gold_cap_reached"] += 1
            continue
        plan, why = plan_query(q, ctx)
        if plan is None:
            funnel[why] += 1
            continue
        built = []
        for tier in bench["tiers"]:
            b, why = bundle_from_plan(plan, tier, ctx)
            if b is None:
                funnel[f"tier_build_failed:{why}"] += 1
                if tier in bench.get("optional_tiers", []):     # stress tier: the query stays, only this tier is missing
                    continue
                built = None
                break
            built.append(b)
        if built is None:
            continue
        if bench.get("prescreen_clean"):
            # fault-free run (= D0 with every fault restored). A query the pipeline cannot answer when nothing is wrong has nothing to attribute.
            b0 = built[0]
            if not evaluate_state(llm, b0, frozenset(b0["fault_units"]), cfg, thr)["correct"]:
                funnel["clean_pipeline_wrong"] += 1
                continue
        per_gold[g] += 1
        kept.append(query_id(q))
        bundles += built
        if len(kept) % 10 == 0:
            print(f"  {len(kept)}/{n_target} queries built  (funnel so far: {dict(funnel)})", flush=True)
    funnel["queries_kept"] = len(kept)

    out_b = ROOT / "data" / "processed" / f"bundles_{slug}_{a.scale}.jsonl"
    out_b.parent.mkdir(parents=True, exist_ok=True)
    with out_b.open("w", encoding="utf-8") as f:
        for b in bundles:
            f.write(json.dumps(b, ensure_ascii=False) + "\n")
    report = {"model": tag, "scale": a.scale, "n_target": n_target, "n_kept": len(kept), "n_bundles": len(bundles), "tiers": bench["tiers"],
              "funnel": dict(funnel), "pairs_attempted": ctx.counters["pairs_attempted"], "pairs_valid": ctx.counters["pairs_valid"],
              "leak_violations": ctx.counters["leak_violations"], "pair_rejections": {k: v for k, v in ctx.counters.items() if k.startswith("pair_reject_")},
              "gold_distribution": dict(per_gold.most_common(12)), "gold_cap": cap, "pipeline_version": PIPELINE_VERSION, "scorer_version": SCORER_VERSION,
              "tagger": spacy_v, "nli": "stub" if stub else a.nli_path, "bundles_file": str(out_b.relative_to(ROOT))}
    rp = ROOT / "reports" / f"p0_bundles_{slug}_{a.scale}.json"
    rp.parent.mkdir(exist_ok=True)
    rp.write_text(json.dumps(report, indent=2))
    print("\n" + json.dumps({k: report[k] for k in ("n_target", "n_kept", "n_bundles", "funnel", "pairs_attempted", "pairs_valid", "leak_violations", "gold_distribution")}, indent=2))
    if len(kept) < n_target:
        print(f"\n[WARN] only {len(kept)} of {n_target} queries survived the funnel; the pilot will be smaller than planned")
    print(f"bundles -> {report['bundles_file']}   report -> {rp.relative_to(ROOT)}")
    return 0 if bundles and ctx.counters["leak_violations"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
