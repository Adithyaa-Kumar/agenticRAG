#!/usr/bin/env python3
"""C1 feasibility gate AND ground-truth enumeration: for every sampled MuSiQue 3-hop question run the agent on the clean pool, then under every
fault configuration over hops {1,2,3} with exhaustive restore states (<= 8 distinct runs per question). Needs Ollama. Resumable via the LLM cache."""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.c1 import enumerate_question, gate_summary  # noqa: E402
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.llm import CachedLLM, OllamaLLM  # noqa: E402
from rsets.musique import hop_info, load_musique, sha256  # noqa: E402


def render(summary: dict, meta: dict) -> str:
    L = ["# C1 GATE (agentic multi-hop RAG, MuSiQue-Ans dev, 3-hop)", "", f"model {meta['model']} | dataset sha256 {meta['sha'][:16]} | agent v{meta['agent_version']} | seed {meta['seed']}", "",
         f"sampled/tried {summary['n_sampled']} | usable (closed-book wrong, clean agent correct, swappable spans) {summary['n_usable']}", "", "funnel: " + json.dumps(summary["funnel"]), "",
         "| config (faulty hops) | n | failed | absorbed | regimes (failed) | usable needed for >= %d failed | questions to try |" % summary["min_failed"], "|---|---|---|---|---|---|---|"]
    for k, c in summary["cells"].items():
        L.append(f"| hops {k} | {c['n']} | {c['failed']} | {c['absorbed']} | {c['regimes']} | {summary['usable_questions_needed'][k]} | {summary['questions_to_try'][k]} |")
    L += ["", f"**GATE DECISION: {summary['decision']}** (GO = every cell has >= {summary['min_failed']} failed trajectories; EXTEND = reachable within {summary['max_tried']} tried questions)"]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw" / "musique" / "musique_ans_v1.0_dev.jsonl"))
    ap.add_argument("--n", type=int, default=0, help="override gate.n_sampled")
    ap.add_argument("--num-ctx", type=int, default=4096)
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "configs" / "c1.yaml").read_text())
    n = a.n or cfg["gate"]["n_sampled"]
    tag = resolve_model(a.model)
    slug = model_slug(tag)
    raw = Path(a.raw)
    if not raw.exists():
        print(f"[FAIL] missing {raw}\n  download: python -c \"from huggingface_hub import hf_hub_download as d; print(d('dgslibisey/MuSiQue','musique_ans_v1.0_dev.jsonl',repo_type='dataset',local_dir=r'{raw.parent}'))\"")
        return 2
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
    qs = load_musique(raw)
    others = sorted({str(st["answer"]).strip() for q in qs for st in q.get("question_decomposition", []) if str(st["answer"]).strip()})
    elig = [q for q in qs if hop_info(q, cfg["hops"])[0] is not None]
    random.Random(cfg["seed"]).shuffle(elig)
    funnel = Counter({"dev_questions": len(qs), "eligible_3hop_verbatim": len(elig)})
    records, t0 = [], time.perf_counter()
    for i, q in enumerate(elig[:n], 1):
        rec, why = enumerate_question(llm, q, cfg["seed"], others, cfg["max_search"], cfg["top_k"])
        if rec is None:
            funnel[why] += 1
        else:
            records.append(rec)
        if i % 10 == 0 or i == min(n, len(elig)):
            print(f"  {i}/{min(n, len(elig))}  usable={len(records)}  {time.perf_counter() - t0:.0f}s  cache hits={llm.hits} misses={llm.misses}", flush=True)
    funnel["usable"] = len(records)
    summary = gate_summary(records, min(n, len(elig)), dict(funnel), cfg["gate"]["min_failed_per_cell"], cfg["gate"].get("max_tried", 700))
    meta = {"model": tag, "sha": sha256(raw), "agent_version": 1, "seed": cfg["seed"]}
    tb = ROOT / "results" / "tables" / f"c1_enum_{slug}.jsonl"
    tb.parent.mkdir(parents=True, exist_ok=True)
    tb.write_text("\n".join(json.dumps(r, ensure_ascii=False) for rec in records for r in rec["rows"].values()) + "\n", encoding="utf-8")
    md = render(summary, meta)
    rp = ROOT / "reports" / f"C1_GATE_{slug}.md"
    rp.parent.mkdir(exist_ok=True)
    rp.write_text(md, encoding="utf-8")
    print("\n" + md)
    print(f"enumeration -> {tb.relative_to(ROOT)}   report -> {rp.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
