#!/usr/bin/env python3
"""Nine released agent configurations of arXiv 2606.21553 against plain RAG with the same prompt. Saved and released answers only, no model call.
Rule: reports/NINE_AGENTS_RULES.md, fixed before the confirmation set was scored.   python scripts\\nine_agents.py"""
from __future__ import annotations

import re

import numpy as np

import pair_repair as P
import reproduce_ablation_paper as R

MODEL, REF, BAR = "qwen2.5_7b", "hybrid", 2.0
NAMES = {"full": "full agent", "hybrid": "hybrid search only (best)", "dense": "dense search only", "sparse": "sparse search only", "no_decomp": "no decomposition", "no_reranker": "no reranker",
         "steps_1": "1 step", "steps_2": "2 steps", "steps_3": "3 steps"}


def ours() -> dict[str, dict]:
    """set -> evidence -> question -> our answer with the agent prompt"""
    swap = P.read_log(R.TABLES / f"swap_2606_21553_{MODEL}.jsonl", lambda x: (x["evidence"], x["prompt"], x["qid"]))
    other = P.read_log(R.TABLES / f"answer_order_hotpot_{MODEL}.jsonl", lambda x: (x["evidence"], x["reader"], x["qid"]))
    out = {}
    for name, log, tag in (("exploration, Phase 3 questions", swap, "agent"), ("CONFIRMATION, other held-out questions", other, "paper")):
        a = {e: {q: R.parse_answer("agent", x["response"]) for (e2, t, q), x in log.items() if e2 == e and t == tag} for e in R.EVIDENCE}
        if not a["plain"] or a["plain"].keys() != a["agent"].keys():
            raise SystemExit(f"[FAIL] saved answers are missing for: {name}. Run scripts/reproduce_ablation_paper.py and scripts/answer_order.py --part hotpot first.")
        out[name] = a
    if set(out["exploration, Phase 3 questions"]["plain"]) & set(out["CONFIRMATION, other held-out questions"]["plain"]):
        raise SystemExit("[FAIL] the two sets share questions")
    return out


def frame(prompt: str) -> tuple[str, str]:
    """the prompt without question and evidence"""
    head, _, tail = R.parse_agent(prompt)
    return re.sub(r"Question: .*?\n\nEvidence:", "Question: Q\n\nEvidence:", head, flags=re.S), tail


def verdict(tops: dict[str, float]) -> tuple[str, list[str]]:
    miss = [s for s, t in tops.items() if t >= BAR]
    return ("NOT SUPPORTED" if miss else "SUPPORTED"), miss


def cost() -> list[str]:
    import duckdb
    L = ["", "## Cost per question on the author's machine (released traces, 5,000 questions)", "", "| system | model calls | median time, all | median time, answer | median time, decomposition |", "|---|---|---|---|---|"]
    for s in ("baseline", "no_decomp", REF, "full"):
        with duckdb.connect(str(R.fetch(s)), read_only=True) as c:
            t = dict(c.execute("select name, median(latency_ms) from spans group by name").fetchall())
            total = c.execute("select median(total_latency_ms) from traces").fetchone()[0]
        d = t.get("decompose", 0.0)
        L.append(f"| {'plain RAG' if s == 'baseline' else NAMES[s]} | {2 if d > 1 else 1} | {total / 1000:.1f} s | {t.get('llm', t.get('synthesize')) / 1000:.1f} s | {d / 1000:.1f} s |")
    return [*L, "", "The decomposition call is not in the released call log; its time and the code (agent/decomposer.py) show it. Plain RAG is faster partly because its prompt asks for a short text, not JSON. PairRepair adds no model call."]


def main() -> int:
    rel = {s: R.load(s) for s in R.SYSTEMS}
    L = ["# Nine agent configurations against plain RAG, same prompt", "", "EM differences in points, 95% interval. Adjusted = (released configuration - released hybrid) + (our hybrid - our plain RAG with the agent prompt)."]
    last = ""
    for name, a in ours().items():
        ids = sorted(a["plain"])
        gold = {q: rel[REF][q]["gold"] for q in ids}
        em = lambda get: np.array([R.em(get(q), gold[q]) for q in ids])
        plain, agent = em(a["plain"].get), em(a["agent"].get)
        out = {s: em(lambda q, s=s: rel[s][q]["pred"]) for s in rel}
        same = {s: 100 * np.mean([bool(p := rel[s][q]["prompt"]) and frame(p) == frame(rel[REF][q]["prompt"] or p) for q in ids]) for s in NAMES}
        L += ["", f"## {name}: {len(ids)}", "", f"our plain RAG with the agent prompt {100 * plain.mean():.1f}, our hybrid {100 * agent.mean():.1f}; our hybrid minus the released one {P.fmt(R.boot(agent - out[REF]))}", "",
              "| configuration | released EM | as published: minus plain RAG with its own prompt | same prompt: adjusted difference | 99.4% interval | same prompt text |", "|---|---|---|---|---|---|"]
        tops, worse = {}, []
        for s, label in NAMES.items():
            d = out[s] - out[REF] + agent - plain
            t, wide = R.boot(d), R.boot(d, tail=2.5 / 9)
            tops[s] = t[2]
            worse += [label] if wide[2] < 0 else []
            L.append(f"| {label} | {100 * out[s].mean():.1f} | {P.fmt(R.boot(out[s] - out['baseline']))} | {P.fmt(t)} | [{wide[1]:.1f}, {wide[2]:.1f}] | {same[s]:.0f}% |")
        v, miss = verdict(tops)
        last = f"**NO CONFIGURATION GAINS {BAR} EM OR MORE FROM ITS EVIDENCE: {v}**" + (f"   upper end at or above +{BAR}: {', '.join(NAMES[s] for s in miss)}" if miss else "") + f"\nworse than plain RAG at 99.4%: {', '.join(worse) or 'none'}"
        L += ["", ("(exploration, no verdict) " if name.startswith("expl") else "") + last]
    L += [*cost(), "", "Rule: reports/NINE_AGENTS_RULES.md"]
    p = R.REPORTS / "NINE_AGENTS.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L) + f"\n\n-> reports/{p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
