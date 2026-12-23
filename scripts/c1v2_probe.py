#!/usr/bin/env python3
"""C1 v2 propagation probe: notes agent on MuSiQue 3-hop, exhaustive restore states per question, pre-registered gate (docs/C1V2_SPEC.md). Needs Ollama; resumable."""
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
from rsets.agent_rag import NOTES_AGENT_VERSION  # noqa: E402
from rsets.c1 import CONFIGS, enumerate_question, propagation_summary  # noqa: E402
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.llm import CachedLLM, OllamaLLM  # noqa: E402
from rsets.musique import hop_info, load_musique, sha256  # noqa: E402


def render(s: dict, meta: dict, funnel: dict, records: list[dict]) -> str:
    L = ["# C1 v2 PROPAGATION PROBE (notes agent, MuSiQue-Ans dev 3-hop)", "", f"model {meta['model']} | dataset sha256 {meta['sha'][:16]} | notes agent v{NOTES_AGENT_VERSION} | seed {meta['seed']}", "",
         "funnel: " + json.dumps(funnel), "", "| single fault | n | applied | failed | absorbed |", "|---|---|---|---|---|"]
    for h, v in s["single"].items():
        L.append(f"| hop {h} | {v['n']} | {v['applied']} | {v['failed']} | {v['absorbed']} |")
    L += ["", "| config | n | failed | absorbed | regimes among failed |", "|---|---|---|---|---|"]
    for H in CONFIGS:
        k = "+".join(map(str, sorted(H)))
        rs = [r["rows"][k] for r in records]
        reg = Counter(r.get("regime") for r in rs if r["status"] == "failed")
        L.append(f"| hops {k} | {len(rs)} | {sum(r['status'] == 'failed' for r in rs)} | {sum(r['status'] == 'absorbed' for r in rs)} | {dict(reg)} |")
    L += ["", f"pooled FAILED k>=2 bundles: {s['k2plus_failed']}  regimes {s['k2plus_regimes']}  structure rate {s['structure_rate']:.3f}", f"checks {s['checks']}", "",
          f"**GATE DECISION: {s['decision']}**   (v1 paragraph agent reference: pooled structure rate ~0.07)"]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw" / "musique" / "musique_ans_v1.0_dev.jsonl"))
    ap.add_argument("--n", type=int, default=0)
    ap.add_argument("--num-ctx", type=int, default=4096)
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "configs" / "c1v2.yaml").read_text())
    pr = cfg["probe"]
    n = a.n or pr["n_sampled"]
    tag = resolve_model(a.model)
    slug = model_slug(tag)
    raw = Path(a.raw)
    if not raw.exists():
        print(f"[FAIL] missing {raw}")
        return 2
    inner = OllamaLLM(tag, host=a.host, options={"num_ctx": a.num_ctx})
    try:
        ok = inner.has_model()
    except Exception as e:
        print(f"[FAIL] Ollama not reachable: {e!r}   start it, check `ollama ps`, keep the window open")
        return 2
    if not ok:
        print(f"[FAIL] model missing -> ollama pull {tag}")
        return 2
    llm = CachedLLM(inner, ROOT / "results" / "cache")
    qs = load_musique(raw)
    others = sorted({str(st["answer"]).strip() for q in qs for st in q.get("question_decomposition", []) if str(st["answer"]).strip()})
    elig = [q for q in qs if hop_info(q, cfg["hops"])[0] is not None]
    random.Random(cfg["seed"]).shuffle(elig)               # same order as the v1 gate: cached closed-book calls are reused
    funnel = Counter({"dev_questions": len(qs), "eligible_3hop_verbatim": len(elig)})
    records, t0, m = [], time.perf_counter(), min(n, len(elig))
    for i, q in enumerate(elig[:n], 1):
        rec, why = enumerate_question(llm, q, cfg["seed"], others, cfg["max_search"], cfg["top_k"], variant="notes")
        if rec is None:
            funnel[why] += 1
        else:
            records.append(rec)
        if i % 10 == 0 or i == m:
            print(f"  {i}/{m}  usable={len(records)}  {time.perf_counter() - t0:.0f}s  cache hits={llm.hits} misses={llm.misses}", flush=True)
    funnel["usable"] = len(records)
    if not records:
        print("[FAIL] no usable questions")
        return 1
    s = propagation_summary(records, pr["min_structure"], pr["min_failed_k2"], pr["min_applied"])
    md = render(s, {"model": tag, "sha": sha256(raw), "seed": cfg["seed"]}, dict(funnel), records)
    tb = ROOT / "results" / "tables" / f"c1v2_enum_{slug}.jsonl"
    tb.parent.mkdir(parents=True, exist_ok=True)
    tb.write_text("\n".join(json.dumps(r, ensure_ascii=False) for rec in records for r in rec["rows"].values()) + "\n", encoding="utf-8")
    rp = ROOT / "reports" / f"C1V2_PROBE_{slug}.md"
    rp.parent.mkdir(exist_ok=True)
    rp.write_text(md, encoding="utf-8")
    print("\n" + md)
    print(f"-> {tb.relative_to(ROOT)}   {rp.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
