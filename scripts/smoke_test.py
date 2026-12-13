#!/usr/bin/env python3
"""R2 smoke test: Ollama reachable, model present, greedy decoding deterministic, speed and VRAM measured."""
from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import resolve_model  # noqa: E402
from rsets.data import contains_match, evidence_texts, load_multihoprag  # noqa: E402
from rsets.llm import OllamaLLM  # noqa: E402

SYSTEM = "Answer the question using only the evidence. Reply with a short answer (a few words, or Yes/No)."


def nvidia_used_mib():
    try:
        o = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10)
        return int(o.stdout.strip().splitlines()[0])
    except Exception:
        return None


def build_msgs(q: dict) -> list[dict]:
    ctx = "\n".join(f"- {e}" for e in evidence_texts(q))
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Evidence:\n{ctx}\n\nQuestion: {q['query']}\nAnswer:"}]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary", help="alias from configs/models.yaml (primary/dev/...) or a literal Ollama tag")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw-dir", default=str(ROOT / "data" / "raw" / "multihoprag"))
    ap.add_argument("--n", type=int, default=5, help="sample questions")
    ap.add_argument("--runs", type=int, default=3, help="determinism repeats")
    ap.add_argument("--num-ctx", type=int, default=4096)
    ap.add_argument("--max-tokens", type=int, default=32)
    a = ap.parse_args()
    a.model = resolve_model(a.model)

    llm = OllamaLLM(a.model, host=a.host, options={"num_ctx": a.num_ctx})
    try:
        llm.tags()
    except Exception as e:
        print(f"[FAIL] Ollama not reachable at {a.host}: {e!r}\n  -> install from https://ollama.com/download, start it, retry")
        return 2
    if not llm.has_model():
        print(f"[FAIL] model '{a.model}' not present\n  -> ollama pull {a.model}")
        return 2

    queries, _ = load_multihoprag(a.raw_dir)
    sample = [q for q in queries if evidence_texts(q)][: a.n]
    probe = build_msgs(sample[0])

    used0 = nvidia_used_mib()
    t0 = time.perf_counter()
    llm.chat(probe, max_tokens=8)                       # warm-up: includes model load
    load_s = time.perf_counter() - t0
    used1 = nvidia_used_mib()

    outs = [llm.chat(probe, max_tokens=a.max_tokens).text for _ in range(a.runs)]
    rows = []
    for q in sample:
        g = llm.chat(build_msgs(q), max_tokens=a.max_tokens)
        rows.append({"qid_type": q.get("question_type"), "pred": g.text.strip(), "gold": q.get("answer"),
                     "match": contains_match(g.text, str(q.get("answer", ""))), "seconds": g.seconds,
                     "prompt_tokens": g.prompt_tokens, "completion_tokens": g.completion_tokens,
                     "gen_tps": g.gen_tps, "server_seconds": g.server_seconds,
                     "prompt_eval_seconds": g.prompt_eval_seconds})

    ps = [m for m in llm.ps() if m.get("name", "").startswith(a.model)]
    vram_frac = (ps[0]["size_vram"] / ps[0]["size"]) if ps and ps[0].get("size") else None
    tps = [r["gen_tps"] for r in rows if r["gen_tps"] > 0]
    avg_s = statistics.mean(r["seconds"] for r in rows)
    ovh = [r["seconds"] - r["server_seconds"] for r in rows if r["server_seconds"] > 0]
    overhead_s = statistics.median(ovh) if ovh else None

    res = {"model": a.model, "options": llm.options, "load_seconds": round(load_s, 1),
           "deterministic": len(set(outs)) == 1, "determinism_outputs": outs,
           "all_nonempty": all(r["pred"] for r in rows),
           "median_gen_tps": round(statistics.median(tps), 1) if tps else None,
           "avg_seconds_per_call": round(avg_s, 2),
           "median_client_overhead_s": None if overhead_s is None else round(overhead_s, 3),
           "median_server_seconds": round(statistics.median(r["server_seconds"] for r in rows), 3),
           "est_minutes_per_1000_calls": round(avg_s * 1000 / 60, 1),
           "gpu_resident_fraction": None if vram_frac is None else round(vram_frac, 3),
           "nvidia_used_mib_before_after_load": [used0, used1], "sanity_matches": sum(r["match"] for r in rows),
           "sample": rows}
    out = ROOT / "manifests" / f"smoke_{re.sub(r'[^A-Za-z0-9._-]', '_', a.model)}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(res, indent=2))

    print(f"model load+first call : {res['load_seconds']} s")
    print(f"decode speed (median) : {res['median_gen_tps']} tokens/s")
    print(f"avg per call          : {res['avg_seconds_per_call']} s  (~{res['est_minutes_per_1000_calls']} min per 1000 calls)")
    print(f"server time (median)  : {res['median_server_seconds']} s   client/network overhead (median): {res['median_client_overhead_s']} s")
    print(f"GPU resident fraction : {res['gpu_resident_fraction']}   nvidia-smi used MiB before/after: {used0}/{used1}")
    print(f"sanity accuracy       : {res['sanity_matches']}/{len(rows)} (plumbing check only, not a result)")
    print(f"[{'PASS' if res['deterministic'] else 'FAIL'}] determinism over {a.runs} runs")
    print(f"[{'PASS' if res['all_nonempty'] else 'FAIL'}] non-empty answers")
    if overhead_s is not None and overhead_s > 0.5:
        print("[WARN] large client-side overhead -> connect via 127.0.0.1, not localhost (Windows IPv6 fallback delay)")
    if vram_frac is not None and vram_frac < 0.9:
        print("[WARN] model is not fully on GPU -> slower; lower --num-ctx or use the 3B dev model while building")
    print(f"details -> {out.relative_to(ROOT)}")
    return 0 if res["deterministic"] and res["all_nonempty"] else 1


if __name__ == "__main__":
    sys.exit(main())
