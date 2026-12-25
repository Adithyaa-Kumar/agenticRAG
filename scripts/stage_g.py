#!/usr/bin/env python3
"""Stage G (docs/STAGE_G_SPEC.md): dead-end vs branch-complete fault injection, paired within question. Fresh mode, resumable via the LLM cache.
python scripts\\stage_g.py --model primary --n 200 --target 15        python scripts\\stage_g.py --dry      (no model: build yield + examples)"""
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
from rsets.branch import CONDS, answer_bank, build_branch, run_question, summarize, support_keys  # noqa: E402
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.llm import make_llm  # noqa: E402
from rsets.musique import hop_info, load_musique, sha256  # noqa: E402
from rsets.stage_e import boot_ci  # noqa: E402


def render(s: dict, meta: dict, funnel: dict) -> str:
    L = ["# STAGE G REPORT (dead-end vs branch-complete faults; fresh mode; agent v1)", "", f"model {meta['model']} | sha256 {meta['sha'][:16]} | funnel {json.dumps(funnel)}", "",
         f"valid questions (no supporting paragraph shared between questions): {s['n']}", "", "| condition | failed | answered with the injected wrong answer |", "|---|---|---|"]
    L += [f"| {c} | {v['failed']}/{v['n']} | {v['adopted']}/{v['n']} |" for c, v in s["per"].items()]
    L += ["", "still correct after the fault, by reason (unexposed = edited paragraph never read; leak = clean hop answer named in another read paragraph; exposed = neither):", ""]
    L += [f"- {c}: {v}" for c, v in s["recovered_why"].items()]
    d, a = s["diff"], s["adopt_diff"]
    L += ["", f"G1 failure rate, branch - dead, hops 1-2, paired: {d[0]:+.2f} [{d[1]:.2f}, {d[2]:.2f}]", f"G2 wrong-answer adoption, branch - dead, hops 1-2: {a[0]:+.2f} [{a[1]:.2f}, {a[2]:.2f}]", ""]
    if s["n"] < 15:
        L.append("**DECISION: TOO-FEW (need >= 15 valid questions)**")
    elif s["n"] < 40:
        L.append(f"**DECISION: {'PILOT-GO' if s['go'] else 'PILOT-STOP'}**   (GO iff G1 >= +0.20 and G2 > 0)")
    else:
        L.append(f"**DECISION: {'G-SUPPORTED' if d[1] > 0 and a[1] > 0 else 'G-NOT-SUPPORTED'}**   (both 95% intervals above 0)")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw" / "musique" / "musique_ans_v1.0_dev.jsonl"))
    ap.add_argument("--n", type=int, default=200, help="built questions tried at most")
    ap.add_argument("--target", type=int, default=15)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    qs = load_musique(a.raw)
    bank = answer_bank(qs)
    elig = [q for q in qs if hop_info(q)[0] is not None]
    random.Random(a.seed).shuffle(elig)
    if a.dry:
        f, shown = Counter(), 0
        for q in elig:
            plan, why = build_branch(q, bank, a.seed)
            f[why or "built"] += 1
            if plan and shown < 5:
                shown += 1
                print(f"\nQ: {q['question']}\n  clean chain: {' -> '.join(h['answer'] for h in plan['info'])}\n  fault chain: {' -> '.join(plan['swaps'])}\n  B2: {plan['branch'][0]['title']}: "
                      f"{plan['branch'][0]['text'][:220]}\n  B3: {plan['branch'][1]['title']}: {plan['branch'][1]['text'][:220]}")
        print("\nbuild funnel:", dict(f))
        return 0
    tag = resolve_model(a.model)
    llm = make_llm(tag, a.host, {"num_ctx": 4096}, ROOT / "results" / "cache", "fresh")
    try:
        if not llm.inner.has_model():
            print(f"[FAIL] model missing -> ollama pull {tag}")
            return 2
    except Exception as e:
        print(f"[FAIL] Ollama not reachable: {e!r}")
        return 2
    funnel, records, used, tried, t0 = Counter({"eligible": len(elig)}), [], set(), 0, time.perf_counter()
    for q in elig:
        if tried >= a.n or len(records) >= a.target:
            break
        if support_keys(q) & used:
            funnel["shares_paragraph_with_accepted"] += 1
            continue
        plan, why = build_branch(q, bank, a.seed)
        if plan is None:
            funnel[why] += 1
            continue
        tried += 1
        rec, why = run_question(llm, q, bank, a.seed)
        funnel[why or "valid"] += 1
        if rec:
            records.append(rec)
            used |= support_keys(q)
        if tried % 5 == 0:
            fl = {c: sum(not r["runs"][c]["correct"] for r in records) for c in CONDS if not c.endswith(":0")}
            print(f"  tried {tried}/{a.n} valid={len(records)} failed={fl}  {time.perf_counter() - t0:.0f}s  calls: hits={llm.hits} misses={llm.misses}", flush=True)
    if not records:
        print("[FAIL] no valid questions", dict(funnel))
        return 1
    slug = model_slug(tag) + "__fresh"
    tb, rp = ROOT / "results" / "tables" / f"stage_g_{slug}.jsonl", ROOT / "reports" / f"STAGE_G_{slug}.md"
    tb.parent.mkdir(parents=True, exist_ok=True)
    rp.parent.mkdir(exist_ok=True)
    tb.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8")
    md = render(summarize(records, boot_ci), {"model": tag, "sha": sha256(a.raw)}, dict(funnel)) + f"\ntiming: {time.perf_counter() - t0:.0f} s for {len(records)} valid of {tried} tried\n"
    rp.write_text(md, encoding="utf-8")
    print("\n" + md + f"-> {tb.relative_to(ROOT)}  {rp.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
