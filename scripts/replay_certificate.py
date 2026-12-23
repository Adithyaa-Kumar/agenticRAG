#!/usr/bin/env python3
"""Stage A: replay certificate for the local inference stack (docs/STAGE_A_SPEC.md). Needs Ollama; bypasses the project cache on purpose.
  run --label L [--shuffle] [--threads N]   one pass over the same 200 real prompts, outputs saved to results/certificate/L.json
  compare                                    byte-identity across all saved passes; verdict CERTIFIED-EXACT (>= 0.99 of prompts identical in every pass) or NOT-CERTIFIED"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.agent_rag import AGENT_SYS, BM25, CLOSED_SYS, FINAL_SYS, _evidence_block  # noqa: E402
from rsets.musique import hop_info, load_musique, pool  # noqa: E402

THRESHOLD = 0.99


def build_prompts(qs: list[dict], n_questions: int = 50) -> dict[str, list[dict]]:
    """4 prompt kinds per question (closed-book, agent turn 1, agent turn with top-2 evidence, final turn with top-4 evidence): 200 prompts of varying length."""
    out = {}
    for q in qs[:n_questions]:
        ps = pool(q)
        sc = BM25([p["title"] + " " + p["text"] for p in ps]).scores(q["question"])
        order = sorted(range(len(ps)), key=lambda i: (-sc[i], i))
        e2, e4 = [ps[i] for i in order[:2]], [ps[i] for i in order[:4]]
        U = lambda ev: f"Question: {q['question']}\n\nEvidence read so far:\n{_evidence_block(ev)}"  # noqa: E731
        out[f"{q['id']}:closed"] = [{"role": "system", "content": CLOSED_SYS}, {"role": "user", "content": f"Question: {q['question']}"}]
        out[f"{q['id']}:t1"] = [{"role": "system", "content": AGENT_SYS}, {"role": "user", "content": U([])}]
        out[f"{q['id']}:t2"] = [{"role": "system", "content": AGENT_SYS}, {"role": "user", "content": U(e2)}]
        out[f"{q['id']}:final"] = [{"role": "system", "content": FINAL_SYS}, {"role": "user", "content": U(e4)}]
    return out


def add_nonce(prompts: dict) -> dict:
    """Prefix the system message with a hash of the whole prompt: different prompts then share no token prefix, so no prefix reuse across requests."""
    out = {}
    for k, m in prompts.items():
        h = hashlib.sha1(json.dumps(m, sort_keys=True).encode()).hexdigest()[:10]
        out[k] = [{**m[0], "content": f"[ref {h}] " + m[0]["content"]}] + m[1:]
    return out


def run_pass(llm, prompts: dict, shuffle: bool, threads: int, seed: int = 0) -> tuple[dict, list]:
    ids = list(prompts)
    if shuffle:
        random.Random(seed + 1).shuffle(ids)
    one = lambda k: (k, llm.chat(prompts[k], max_tokens=60).text)  # noqa: E731
    if threads > 1:
        with ThreadPoolExecutor(threads) as ex:
            res = list(ex.map(one, ids))
    else:
        res = [one(k) for k in ids]
    return dict(res), ids


def compare(runs: dict[str, dict]) -> dict:
    labels = sorted(runs)
    ids = sorted(set.intersection(*[set(r) for r in runs.values()]))
    ref = labels[0]
    per = {L: sum(runs[L][k] == runs[ref][k] for k in ids) / len(ids) for L in labels}
    all_same = sum(len({runs[L][k] for L in labels}) == 1 for k in ids) / len(ids)
    return {"n_prompts": len(ids), "runs": labels, "reference": ref, "agreement_with_reference": per, "identical_in_all_runs": all_same,
            "verdict": "CERTIFIED-EXACT" if all_same >= THRESHOLD else "NOT-CERTIFIED"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "compare"])
    ap.add_argument("--label", default="")
    ap.add_argument("--shuffle", action="store_true")
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--nonce", action="store_true", help="history-independence candidate 1: unique leading hash per prompt")
    ap.add_argument("--fresh", action="store_true", help="history-independence candidate 2: unload the model after every request (keep_alive 0s)")
    ap.add_argument("--prefix", default="", help="compare: only passes whose label starts with this")
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw" / "musique" / "musique_ans_v1.0_dev.jsonl"))
    a = ap.parse_args()
    d = ROOT / "results" / "certificate"
    d.mkdir(parents=True, exist_ok=True)
    if a.mode == "compare":
        runs = {p.stem: json.loads(p.read_text(encoding="utf-8"))["outputs"] for p in sorted(d.glob(a.prefix + "*.json"))}
        if len(runs) < 2:
            print("need >= 2 saved passes")
            return 2
        r = compare(runs)
        meta = {p.stem: {k: v for k, v in json.loads(p.read_text(encoding="utf-8")).items() if k != "outputs"} for p in sorted(d.glob(a.prefix + "*.json"))}
        txt = json.dumps({**r, "passes": meta}, indent=2)
        (ROOT / "reports").mkdir(exist_ok=True)
        (ROOT / "reports" / f"REPLAY_CERTIFICATE{'_' + a.prefix if a.prefix else ''}.json").write_text(txt, encoding="utf-8")
        print(txt)
        print(f"\nVERDICT: {r['verdict']}  (identical in every pass: {r['identical_in_all_runs']:.3f}; threshold {THRESHOLD})")
        return 0
    if not a.label:
        print("--label required")
        return 2
    from rsets.config import resolve_model
    from rsets.llm import OllamaLLM
    tag = resolve_model(a.model)
    llm = OllamaLLM(tag, host=a.host, keep_alive="0s" if a.fresh else "30m")
    try:
        if not llm.has_model():
            print(f"[FAIL] model missing -> ollama pull {tag}")
            return 2
    except Exception as e:
        print(f"[FAIL] Ollama not reachable: {e!r}")
        return 2
    qs = [q for q in load_musique(a.raw) if hop_info(q)[0] is not None]
    random.Random(0).shuffle(qs)
    prompts = build_prompts(qs)
    if a.nonce:
        prompts = add_nonce(prompts)
    t0 = time.perf_counter()
    outs, order = run_pass(llm, prompts, a.shuffle, a.threads)
    rec = {"label": a.label, "shuffle": a.shuffle, "threads": a.threads, "nonce": a.nonce, "fresh": a.fresh, "model": tag, "ollama_version": llm.version(), "digest": llm.digest(), "options": llm.options,
           "seconds": round(time.perf_counter() - t0, 1), "outputs": outs}
    (d / f"{a.label}.json").write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    print(f"pass {a.label}: {len(outs)} prompts in {rec['seconds']}s -> results/certificate/{a.label}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
