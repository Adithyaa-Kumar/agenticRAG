#!/usr/bin/env python3
"""Repair sets: diagnose every chain of a question separately, then repair all broken chains together. No LLM call, nothing trained.
1 anchors       evidence passages whose title is named in the question
2 diagnosis     an anchor is broken when a linked passage outside the evidence covers more of the question with it than any linked passage it already holds
3 repair set    one passage per broken anchor, worst gap first, at most 3; anchors and new partners are never dropped; still 10 passages
4 fallback      no broken anchor: PairRepair as it passed Phase 5 (at most one change)
Stage 1 (kill test, rules in reports/REPAIR_SET_PROPOSAL.md): the bridge-comparison questions of the used 2WikiMultiHopQA set. Exploration, not a final result.
python scripts\\repair_set.py            about 235 new calls; resumable; needs the saved answers of pair_repair_wide.py"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.request

import numpy as np

import pair_repair as P
import pair_repair_wide as W
import reproduce_ablation_paper as R

LIMIT, SET, KIND, BAR = 3, "2wikimultihopqa", "bridge_comparison", 5.0


def diagnose(C: P.Corpus, question: str, S: list[int]) -> list[tuple[float, int, int]]:
    """-> broken anchors as (gap, anchor, best missing partner), worst first. No gold labels are used."""
    w = {x: C.idf(x) for x in set(C.stems(question))}
    tot, held_set, named = sum(w[x] for x in sorted(w)) or 1.0, set(S), C.named_in(question)

    def cov(a, b):
        return sum(w[x] for x in sorted(w.keys() & (C.set[a] | C.set[b]))) / tot

    out = []
    for a in dict.fromkeys(i for i in S if i in named):
        near = (C.out[a] | (C.inn[a] if len(C.inn[a]) <= P.HUB else set())) - {a}
        have = max((cov(a, p) for p in near & held_set), default=cov(a, a))
        new = min(((-cov(a, j), j) for j in near - held_set), default=None)
        if new and -new[0] - have > 1e-9:
            out.append((round(-new[0] - have, 9), a, new[1]))      # rounded, so that equal gaps are ordered the same way in every run
    return sorted(out, reverse=True)


def repair_set(C: P.Corpus, question: str, S: list[int]) -> list[int]:
    broken = diagnose(C, question, S)
    if not broken:
        for j, i in P.pick("gap", C, question, S):
            S = P.change(S, j, i)[0]
        return S
    keep, T = {a for _, a, _ in broken}, list(S)
    for _, _, j in broken[:LIMIT]:
        if j in T:
            continue
        keep.add(j)
        if len(T) >= P.BUDGET:
            d = max((k for k in range(len(T)) if T[k] not in keep), default=len(T) - 1)
            T = [*T[:d], *T[d + 1:]]
        T.append(j)
    return T


def verdict(gain: tuple) -> str:
    """Fixed in reports/REPAIR_SET_PROPOSAL.md: repair set minus one change, at least +5 EM and the 95% interval above 0."""
    return "SURVIVES, go to stage 2" if gain[0] >= BAR and gain[1] > 0 else "KILLED"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--saved", action="store_true", help="use the saved answers only; Ollama is not needed")
    a = ap.parse_args()
    a.host, model = "" if a.saved else a.host, "qwen2.5:7b"
    if not a.saved:
        try:
            with urllib.request.urlopen(a.host + "/api/tags", timeout=10) as r:
                if model not in {m["name"] for m in json.loads(r.read())["models"]}:
                    print(f"[FAIL] run: ollama pull {model}")
                    return 2
        except OSError as e:
            print(f"[FAIL] Ollama is not running: {e!r}")
            return 2
    C, Q = W.load(SET)
    hy = W.ranks(C, Q, SET, a.host)[1]
    t, key = W.template(), lambda p: hashlib.sha256(p.encode()).hexdigest()[:24]
    done = {**P.read_log(R.TABLES / "wide_qwen2.5_7b.jsonl", lambda x: x["key"]), **P.read_log(R.TABLES / "repair_set_qwen2.5_7b.jsonl", lambda x: x["key"])}
    rows, long, missing = [], 0, 0
    for n, (x, pool) in enumerate(zip(Q, hy)):
        base = W.prompt_of(t, C, x["q"], pool[: W.K])
        if x["type"] != KIND or len(base) / 3.5 > P.MAX_TOK:
            continue
        E = {"original": pool[: W.K], "one": W.build_arm("main", C, x, pool), "set": repair_set(C, x["q"], pool[: W.K])}
        if n < 500:
            E["ceiling"] = W.build_arm("ceiling", C, x, pool)
        for arm, back in (("one", "original"), ("ceiling", "original"), ("set", "one")):    # a prompt that does not fit falls back, as in the wider test
            if arm in E and len(W.prompt_of(t, C, x["q"], E[arm])) / 3.5 > P.MAX_TOK:
                E[arm], long = E[back], long + 1
        pr = {arm: W.prompt_of(t, C, x["q"], S) for arm, S in E.items()}
        missing += sum(key(pr[arm]) not in done for arm in ("original", "one"))
        rows.append((x, E, pr))
    if missing:
        print(f"[FAIL] {missing} answers of the wider test are not in {R.TABLES}. Run scripts/pair_repair_wide.py first.")
        return 1
    todo = {key(pr[arm]): (x["id"], arm, pr[arm]) for x, _, pr in rows for arm in pr if key(pr[arm]) not in done}
    print(f"{len(rows)} questions, calls to do {len(todo)}", flush=True)
    t0 = time.perf_counter()
    if todo:
        R.TABLES.mkdir(parents=True, exist_ok=True)
        with (R.TABLES / "repair_set_qwen2.5_7b.jsonl").open("a", encoding="utf-8") as f:
            f.write("\n" if f.tell() else "")
            for i, (k, (qid, arm, p)) in enumerate(todo.items(), 1):
                done[k] = {"key": k, "arm": arm, "qid": qid, **R.ask(a.host, model, "agent", p)}
                f.write(json.dumps(done[k], ensure_ascii=False) + "\n")
                f.flush()
                if i in (10, 50) or i % 50 == 0 or i == len(todo):
                    el = time.perf_counter() - t0
                    print(f"  {i}/{len(todo)}  {el / i:.1f} s per call  about {el / i * (len(todo) - i) / 60:.0f} min left", flush=True)

    ans = lambda pr, arm: R.parse_answer("agent", done[key(pr[arm])]["response"])
    em = {arm: np.array([W.best(R.em, ans(pr, arm), x["answers"]) for x, _, pr in rows if arm in pr]) for arm in ("original", "one", "set", "ceiling")}
    f1 = {arm: np.array([W.best(R.f1, ans(pr, arm), x["answers"]) for x, _, pr in rows if arm in pr]) for arm in em}
    full = {arm: np.array([x["gold"] <= set(E[arm]) for x, E, _ in rows if arm in E]) for arm in em}
    half = np.array(["ceiling" in E for _, E, _ in rows])
    name = {"original": "hybrid search", "one": "PairRepair, one change", "set": "REPAIR SET", "ceiling": "ceiling: missing gold inserted"}
    L = ["# Repair sets, stage 1: kill test on two-chain questions", "", f"{len(rows)} bridge-comparison questions of 2WikiMultiHopQA, {model}, hybrid search start, same reader prompt. Exploration set.", "",
         "| evidence | questions | all gold evidence | EM | F1 | EM change against one change |", "|---|---|---|---|---|---|"]
    for arm in em:
        ref = em["one"][half] if arm == "ceiling" else em["one"]
        L.append(f"| {name[arm]} | {len(em[arm])} | {100 * full[arm].mean():.1f} | {100 * em[arm].mean():.1f} | {100 * f1[arm].mean():.1f} | {'-' if arm == 'one' or not len(ref) else P.fmt(R.boot(em[arm] - ref))} |")
    g = R.boot(em["set"] - em["one"])
    L += ["", f"**STAGE 1: {verdict(g)}**   repair set minus one change: EM {P.fmt(g)} (needs at least +{BAR:.0f} and the interval above 0)",
          f"   repair set minus original: EM {P.fmt(R.boot(em['set'] - em['original']))}", ""]
    for lab, m in (("evidence completed by the set", ~full["one"] & full["set"]), ("already complete", full["one"] & full["set"]), ("still incomplete", ~full["set"])):
        if m.any():
            L.append(f"   {lab}: {int(m.sum())} questions, EM {100 * em['one'][m].mean():.1f} -> {100 * em['set'][m].mean():.1f}")
    n = [len(set(E["set"]) - set(E["original"])) for _, E, _ in rows]
    L += ["", f"passages changed by the set: 0 in {n.count(0)}, 1 in {n.count(1)}, 2 in {n.count(2)}, 3 in {n.count(3)} questions; prompts that did not fit: {long}; unfinished answers: {sum(done[key(p)].get('finish') in ('length', 'repeat_limit') for _, _, pr in rows for p in pr.values())}"]
    text = "\n".join(L) + "\n"
    R.REPORTS.mkdir(parents=True, exist_ok=True)
    (R.REPORTS / "REPAIR_SET_STAGE1.md").write_text(text, encoding="utf-8")
    print("\n" + text + "\n-> reports/REPAIR_SET_STAGE1.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
