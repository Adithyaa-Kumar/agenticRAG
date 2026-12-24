#!/usr/bin/env python3
"""Stage D (docs/STAGE_CD_SPEC.md): redundant persistent corruption pilot, fresh mode, pre-registered gates D1-D4. Resumable via the LLM cache.
python scripts\\stage_d.py --model primary --n 250 --target 40      (about 3 h for 40 valid questions; Ollama must stay up)"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.llm import make_llm  # noqa: E402
from rsets.musique import hop_info, load_musique, sha256  # noqa: E402
from rsets.nli import NLI  # noqa: E402
from rsets.redundancy import enumerate_redundant, summarize  # noqa: E402


def render(s: dict, meta: dict, funnel: dict) -> str:
    L = [f"# STAGE D REPORT (redundant persistent corruption of hop {meta.get('hop', 3)}, {meta.get('copies', 3)} copies; fresh mode; agent v1)", "", f"model {meta['model']} | sha256 {meta['sha'][:16]} | funnel {json.dumps(funnel)}", "",
         f"valid questions (mirrors valid, clean run correct): {s['n_valid_questions']}", "", "| k copies corruptible | n | failed | absorbed | base_fail | regimes among failed |", "|---|---|---|---|---|---|"]
    for k, c in sorted(s["per_k"].items(), key=lambda kv: int(kv[0])):
        L.append(f"| {k} | {c['n']} | {c['failed']} | {c['absorbed']} | {c['base_fail']} | {c['regimes']} |")
    L += ["", f"failed bundles with k>=2: {s['k2plus_failed']}", f"non-trivial share (minimal family != 'restore exactly the corrupted copies the agent read'): {s['nontrivial_share']:.3f}",
          "structural floor (exact family match, failed k>=2 bundles): " + ", ".join(f"{m} {v:.2f}" for m, v in s["structural_floor"].items()), "",
          "gates: " + "  ".join(f"{k}={'PASS' if v else 'FAIL'}" for k, v in s["checks"].items()), "", f"**DECISION: {s['decision']}**   (D1 >= 30 questions, D2 >= 20 failed k>=2 bundles, D3 >= 0.30, D4 best floor <= 0.60; thresholds fixed in docs/STAGE_CD_SPEC.md)"]
    if meta.get("timing"):
        L += ["", meta["timing"]]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw" / "musique" / "musique_ans_v1.0_dev.jsonl"))
    ap.add_argument("--nli-path", default=str(ROOT / "models" / "hf" / "nli-deberta-v3-base"))
    ap.add_argument("--n", type=int, default=250, help="questions TRIED at most")
    ap.add_argument("--target", type=int, default=40, help="stop once this many valid questions are enumerated")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--hop", type=int, default=3, help="which hop's supporting paragraph is duplicated (docs/STAGE_F_SPEC.md)")
    ap.add_argument("--copies", type=int, default=3, help="original + (copies-1) validated mirrors, up to 5")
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
    nli = NLI(a.nli_path)
    nli.self_test()
    print("NLI self-test passed")
    qs = load_musique(a.raw)
    others = sorted({str(st["answer"]).strip() for q in qs for st in q.get("question_decomposition", []) if str(st["answer"]).strip()})
    elig = [q for q in qs if hop_info(q)[0] is not None]
    random.Random(a.seed).shuffle(elig)
    funnel, records, t0 = Counter({"eligible": len(elig)}), [], time.perf_counter()
    tried = 0
    for q in elig[:a.n]:
        tried += 1
        rec, why = enumerate_redundant(llm, q, a.seed, others, nli, hop=a.hop, copies=a.copies)
        funnel[why or "valid"] += 1
        if rec:
            records.append(rec)
        if tried % 5 == 0:
            s = summarize(records) if records else {"k2plus_failed": 0}
            print(f"  tried {tried}/{a.n} valid={len(records)} failed_k2+={s['k2plus_failed']}  {time.perf_counter() - t0:.0f}s  calls: hits={llm.hits} misses={llm.misses}", flush=True)
        if len(records) >= a.target:
            break
    if not records:
        print("[FAIL] no valid questions", dict(funnel))
        return 1
    slug = model_slug(tag) + "__fresh" + ("" if (a.hop, a.copies) == (3, 3) else f"_h{a.hop}_c{a.copies}")
    elapsed = time.perf_counter() - t0
    tb = ROOT / "results" / "tables" / f"stage_d_enum_{slug}.jsonl"
    tb.parent.mkdir(parents=True, exist_ok=True)
    tb.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8")
    summ = summarize(records)
    if len(records) < 30:
        summ["decision"] = "PILOT-ONLY (the pre-registered gates need >= 30 valid questions)"
    per = elapsed / len(records)
    timing = (f"timing: {elapsed:.0f} s for {tried} tried / {len(records)} valid = {per:.0f} s per valid question; projected {per * 40 / 3600:.1f} h for 40 valid questions "
              f"(cache hits make a rerun cheaper); failed k={a.copies} bundles {summ['per_k'].get(str(a.copies), {}).get('failed', 0)} of {len(records)} valid")
    md = render(summ, {"model": tag, "sha": sha256(a.raw), "hop": a.hop, "copies": a.copies, "timing": timing}, dict(funnel))
    rp = ROOT / "reports" / f"STAGE_D_{slug}.md"
    rp.parent.mkdir(exist_ok=True)
    rp.write_text(md, encoding="utf-8")
    print("\n" + md + f"-> {tb.relative_to(ROOT)}  {rp.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
