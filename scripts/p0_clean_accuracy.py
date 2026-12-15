#!/usr/bin/env python3
"""P0.2: clean accuracy of a model on inference queries, WITH evidence and CLOSED-BOOK (control).

Why closed-book: gold answers are concentrated, so a model can be right from prior knowledge alone. A repair set is only
meaningful where the answer depends on the evidence: correct with evidence AND wrong without it. Outputs are tagged by model.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.data import evidence_texts, load_multihoprag, norm  # noqa: E402
from rsets.llm import CachedLLM, OllamaLLM  # noqa: E402
from rsets.scoring import SCORER_VERSION, clean_prediction, entity_correct  # noqa: E402

SYS_EV = "Answer the question using only the evidence. Reply with only the answer (a name or short phrase), no explanation."
SYS_CB = "Answer the question from your own knowledge. Reply with only the answer (a name or short phrase), no explanation. If unsure, give your best guess."


def qid(q: dict) -> str:
    return hashlib.sha1(q["query"].encode("utf-8")).hexdigest()[:10]


def msgs_evidence(q: dict) -> list[dict]:
    ctx = "\n".join(f"- {e}" for e in evidence_texts(q))
    return [{"role": "system", "content": SYS_EV}, {"role": "user", "content": f"Evidence:\n{ctx}\n\nQuestion: {q['query']}\nAnswer:"}]


def msgs_closed(q: dict) -> list[dict]:
    return [{"role": "system", "content": SYS_CB}, {"role": "user", "content": f"Question: {q['query']}\nAnswer:"}]


def rate(xs):
    xs = list(xs)
    return round(sum(xs) / len(xs), 4) if xs else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw-dir", default=str(ROOT / "data" / "raw" / "multihoprag"))
    ap.add_argument("--limit", type=int, default=0, help="0 = all inference queries")
    ap.add_argument("--num-ctx", type=int, default=4096)
    ap.add_argument("--max-tokens", type=int, default=16)
    a = ap.parse_args()

    tag = resolve_model(a.model)
    slug = model_slug(tag)
    thr = yaml.safe_load((ROOT / "configs" / "scoring.yaml").read_text())["entity"]["threshold"]
    gate = yaml.safe_load((ROOT / "configs" / "gates" / "phase0.yaml").read_text())["clean_accuracy_min"]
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
    inf = [q for q in queries if q.get("question_type") == "inference_query" and evidence_texts(q)]
    if a.limit:
        inf = inf[: a.limit]
    top = [g for g, _ in Counter(norm(q["answer"]) for q in inf).most_common(2)]

    rows, t0 = [], time.perf_counter()
    for i, q in enumerate(inf, 1):
        p_ev = clean_prediction(llm.chat(msgs_evidence(q), max_tokens=a.max_tokens).text)
        p_cb = clean_prediction(llm.chat(msgs_closed(q), max_tokens=a.max_tokens).text)
        ce, cc = entity_correct(p_ev, q["answer"], thr), entity_correct(p_cb, q["answer"], thr)
        rows.append({"qid": qid(q), "question": q["query"], "gold": q["answer"], "pred_evidence": p_ev, "pred_closed": p_cb,
                     "correct_evidence": ce, "correct_closed": cc, "evidence_dependent": ce and not cc,
                     "gold_in_top2_prior": norm(q["answer"]) in top})
        if i % 100 == 0 or i == len(inf):
            print(f"  {i}/{len(inf)}  {time.perf_counter() - t0:.0f}s  cache hits={llm.hits} misses={llm.misses}", flush=True)

    top_slice = [r for r in rows if r["gold_in_top2_prior"]]
    rest_slice = [r for r in rows if not r["gold_in_top2_prior"]]
    summ = {"model": tag, "digest": inner.digest(), "ollama_version": inner.version(), "options": inner.options,
            "scorer_version": SCORER_VERSION, "scoring_threshold": thr, "n": len(rows),
            "acc_with_evidence": rate(r["correct_evidence"] for r in rows), "acc_closed_book": rate(r["correct_closed"] for r in rows),
            "evidence_dependent_n": sum(r["evidence_dependent"] for r in rows),
            "evidence_dependent_frac": rate(r["evidence_dependent"] for r in rows),
            "top2_prior_answers": top, "top2_prior_share": rate(r["gold_in_top2_prior"] for r in rows),
            "acc_evidence_top2_slice": rate(r["correct_evidence"] for r in top_slice),
            "acc_closed_top2_slice": rate(r["correct_closed"] for r in top_slice),
            "acc_evidence_rest": rate(r["correct_evidence"] for r in rest_slice),
            "acc_closed_rest": rate(r["correct_closed"] for r in rest_slice), "gate_clean_accuracy_min": gate}
    summ["gate_pass"] = summ["acc_with_evidence"] is not None and summ["acc_with_evidence"] >= gate

    out = ROOT / "results" / "tables"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"p0_2_clean_accuracy_{slug}.json").write_text(json.dumps(summ, indent=2))
    with (out / f"p0_2_rows_{slug}.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    frame = ROOT / "data" / "processed" / f"p0_inference_frame_{slug}.json"
    frame.parent.mkdir(parents=True, exist_ok=True)
    frame.write_text(json.dumps([{"qid": r["qid"], "evidence_dependent": r["evidence_dependent"]} for r in rows]))
    print("\n" + json.dumps({k: v for k, v in summ.items() if k not in ("options", "digest")}, indent=2))
    print(f"\n[{'PASS' if summ['gate_pass'] else 'FAIL'}] clean accuracy with evidence {summ['acc_with_evidence']} vs gate {gate}")
    print(f"outputs -> results/tables/p0_2_*_{slug}.*, data/processed/p0_inference_frame_{slug}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
