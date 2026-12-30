#!/usr/bin/env python3
"""Answers with evidence repaired from all of Wikipedia, and the pair-score ablation at that scale. Rules: reports/WIKI_ANSWER_RULES.md, fixed before the run.
Needs the index of pair_repair_wiki.py. Step 1 picks passages (processor only), step 2 asks the model. Resumable.
python scripts\\wiki_answers.py            (--n 5 for a trial, --saved to print the report again without Ollama)
Second model: python scripts\\wiki_answers.py --part B --model llama3.1:8b"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
import urllib.request

import numpy as np

import pair_repair as P
import pair_repair_wiki as V
import reproduce_ablation_paper as R

ARMS = {"gap": "PairRepair", "rule": "no gap check (best pair, always)", "alone": "best single linked passage, always", "bm25": "next BM25 passage, always"}
START = {"wiki": "B. BM25 over all of Wikipedia", "plain": "A. paper's plain RAG", "agent": "A. paper's best agent"}
BAR = 2.0


def progress(n: int, total: int, t0: float, what: str):
    if n in (10, 100) or n % 500 == 0 or n == total:
        el = time.perf_counter() - t0
        print(f"  {n}/{total}  {el / n:.1f} s per {what}  about {el / n * (total - n) / 3600:.1f} h left", flush=True)


def gpu_temp() -> int | None:
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10)
        return int(r.stdout.split()[0])
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


def cool(rest: float, limit: int):
    """Between two calls only: rest, and above the limit wait until the GPU is 12 degrees cooler (10 minutes at most). Prompts and answers are not touched."""
    time.sleep(rest)
    t = gpu_temp() if limit else None
    if t is None or t < limit:
        return
    print(f"  GPU at {t} C, waiting to cool down ...", flush=True)
    for _ in range(60):
        time.sleep(10)
        t = gpu_temp()
        if t is None or t <= limit - 12:
            break
    print(f"  going on at {t} C", flush=True)


def append(path, row: dict, first: bool):
    with path.open("a", encoding="utf-8") as f:
        f.write(("\n" if first and f.tell() else "") + json.dumps(row, ensure_ascii=False) + "\n")   # a line cut off by a crash stays alone


def pick_sets(W, small, data, questions, todo, path) -> dict:
    """(start, question) -> evidence ids and the choice of every arm"""
    done = P.read_log(path, lambda x: (x["start"], x["qid"]))
    place = {q: i for i, q in enumerate(questions)}
    left = sorted((k for k in todo if k not in done), key=lambda k: place[k[1]])       # all starts of a question together: one search instead of up to three
    print(f"step 1, picking passages: {len(todo)} cases, {len(left)} to do", flush=True)
    t0 = time.perf_counter()
    for n, (e, q) in enumerate(left, 1):
        found = W.search(questions[q])
        S = found[:V.K] if e == "wiki" else [W.hold(small.title[i], small.text[i]) for i in P.evidence(small, R.EVIDENCE[e], data[e][q]["prompt"])[1]]
        if min(S, default=0) < 0:
            raise SystemExit(f"[FAIL] a passage of question {q} is not in the snapshot; its id would not survive a restart")
        c = V.choices(W, questions[q], S)[0]
        c["bm25"] = next(((j, None) for j in found if j not in S), None)
        done[e, q] = {"start": e, "qid": q, "S": S, "arms": c}
        append(path, done[e, q], n == 1)
        progress(n, len(left), t0, "case")
    return done


def prompts(W, data, sets, todo) -> tuple[dict, set, int]:
    """(start, question) -> (prompt with the original evidence, prompt after PairRepair, whether the repair was made)"""
    out, long, back = {}, set(), 0
    for e, q in todo:
        x = sets[e, q]
        head, ap, tail = R.parse_agent(data["agent"][q]["prompt"])
        show = lambda i: (f"title={W.doc(i)[0]!r}", W.doc(i)[1])
        ps = ap if e == "agent" else [(f"title={h!r}", t) for h, t in R.parse_plain(data["plain"][q]["prompt"])[0]] if e == "plain" else [show(i) for i in x["S"]]
        fits = lambda p: len(p) / 3.5 <= P.MAX_TOK
        old = new = head + R.join_passages(ps) + tail
        if not fits(old):
            long.add((e, q))
            continue
        if x["arms"]["gap"]:
            j, i = x["arms"]["gap"]
            d = P.change(x["S"], j, i)[1]
            new = head + R.join_passages([p for k, p in enumerate(ps) if k != d] + [show(j)]) + tail
            if not fits(new):
                new, back = old, back + 1
        out[e, q] = old, new, new != old
    return out, long, back


def saved_answers(model: str, tag: str) -> dict:
    """earlier answers of this model to exactly the same prompts"""
    old = {}
    for name in (f"answer_order_hotpot_{tag}", f"pair_repair_{tag}"):
        old |= P.read_log(R.TABLES / f"{name}.jsonl", lambda x: x["key"])
    swap = P.read_log(R.TABLES / f"swap_2606_21553_{tag}.jsonl", lambda x: (x["evidence"], x["prompt"], x["qid"]))
    if swap:
        samples, ps, _ = R.plan(500)
        for q in (q for s in samples for q in s):
            for e in R.EVIDENCE:
                if (e, "agent", q) in swap:
                    old[P.key(ps[q][e, "agent"])] = swap[e, "agent", q]
    return old


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=0, help="first n questions of each part, for a trial")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--part", choices=("all", "B"), default="all", help="B = search over all of Wikipedia only (second model)")
    ap.add_argument("--rest", type=float, default=0, help="seconds of rest after every call, against heat")
    ap.add_argument("--max-temp", type=int, default=0, help="wait when the GPU reaches this temperature in C")
    ap.add_argument("--saved", action="store_true", help="use the saved answers only")
    a = ap.parse_args()
    a.host = "" if a.saved else a.host
    parts = {e: name for e, name in START.items() if a.part == "all" or e == "wiki"}
    if not (V.DATA / "wiki.sqlite").exists():
        print("[FAIL] the Wikipedia index is missing. Run: python scripts\\pair_repair_wiki.py --n 20")
        return 2
    if a.host:
        try:
            with urllib.request.urlopen(a.host + "/api/tags", timeout=10) as r:
                have = [m["name"] for m in json.loads(r.read())["models"]]
        except OSError as e:
            print(f"[FAIL] Ollama is not running: {e!r}")
            return 2
        if a.model not in have:
            print(f"[FAIL] missing model. Run: ollama pull {a.model}")
            return 2
    V.quiet()
    W = V.Wiki(V.DATA / "wiki.sqlite")
    small, gold = P.corpus()
    data = {e: R.load(s) for e, s in R.EVIDENCE.items()}
    held = [q for q in R.held_out(data["agent"])["held out"] if all(data[e][q]["prompt"] for e in data)]
    questions = {q: R.parse_plain(data["plain"][q]["prompt"])[1] for q in held}
    phase3 = {q for s in R.plan(500)[0] for q in s}
    todo = [("wiki", q) for q in [q for q in held if q not in phase3][: a.n or 1000]] + [(e, q) for e in ("plain", "agent") if e in parts for q in held[: a.n or None]]
    tag = re.sub(r"[^A-Za-z0-9.]", "_", a.model)
    R.TABLES.mkdir(parents=True, exist_ok=True)
    sets = pick_sets(W, small, data, questions, todo, R.TABLES / "wiki_sets.jsonl")
    B, long, back = prompts(W, data, sets, todo)

    log = R.TABLES / f"wiki_answers_{tag}.jsonl"
    done = saved_answers(a.model, tag) | P.read_log(log, lambda x: x["key"])
    ask = {P.key(p): (e, q, p) for (e, q), v in B.items() for p in v[:2] if P.key(p) not in done}
    print(f"step 2, answers: {len({P.key(p) for v in B.values() for p in v[:2]})} different prompts, calls to do {len(ask)}", flush=True)
    t0 = time.perf_counter()
    for n, (k, (e, q, p)) in enumerate(ask.items(), 1):
        done[k] = {"key": k, "start": e, "qid": q, **R.ask(a.host, a.model, "agent", p)}
        append(log, done[k], n == 1)
        progress(n, len(ask), t0, "call")
        if (a.rest or a.max_temp) and n < len(ask):
            cool(a.rest, a.max_temp)

    trial, b = "TRIAL SIZE, NOT A RESULT: " if a.n else "", lambda d: P.fmt(R.boot(d))
    G = {q: {V.same(t) for t in gold[q]} for q in held}
    full = lambda q, S: float(G[q] <= {W.doc(i)[0] for i in S})
    text = lambda p: R.parse_answer("agent", done[P.key(p)]["response"])
    L = [f"# Answers with evidence repaired from {W.n:,} Wikipedia introductions", "", f"{a.model}, the paper's agent prompt, answer first. Method frozen.", "",
         "| start | questions | repaired | complete evidence | EM | F1 | EM gain | F1 gain |", "|---|---|---|---|---|---|---|---|"]
    verdicts, why = [], ["", "### Where the gain comes from", "", "| start | group | questions | EM before | EM after |", "|---|---|---|---|---|"]
    for e, name in parts.items():
        ids = [q for s, q in B if s == e]
        new = {q: P.change(sets[e, q]["S"], *sets[e, q]["arms"]["gap"])[0] if B[e, q][2] else sets[e, q]["S"] for q in ids}
        f0, f1 = (np.array([full(q, S) for q, S in z]) for z in ([(q, sets[e, q]["S"]) for q in ids], new.items()))
        m = {k: [np.array([fn(text(B[e, q][i]), data["agent"][q]["gold"]) for q in ids]) for i in (0, 1)] for k, fn in (("em", R.em), ("f1", R.f1))}
        moved = np.array([B[e, q][2] for q in ids])
        s = lambda v: f"{100 * np.mean(v):.1f}"
        gain = R.boot(m["em"][1] - m["em"][0])
        L.append(f"| {name} | {len(ids)} | {s(moved)}% | {s(f0)} -> {s(f1)} | {s(m['em'][0])} -> {s(m['em'][1])} | {s(m['f1'][0])} -> {s(m['f1'][1])} | {P.fmt(gain)} | {b(m['f1'][1] - m['f1'][0])} |")
        verdicts.append(f"**{name}: {trial}{'PASS' if gain[0] >= BAR and gain[1] > 0 else 'FAIL'}**   EM {P.fmt(gain)} (needs at least +{BAR}, interval above 0)")
        for g, k in (("repair completed the evidence", moved & (f1 > f0)), ("repaired, still incomplete", moved & (f1 == 0) & (f0 == 0)), ("repaired although already complete", moved & (f0 == 1))):
            if k.any():
                why.append(f"| {name} | {g} | {int(k.sum())} | {s(m['em'][0][k])} | {s(m['em'][1][k])} |")
    abl = ["", "### Ablation at full scale, complete evidence (all picked cases, no model)", "", "| start | cases | before | " + " | ".join(ARMS.values()) + " | pair minus single | gap check minus none |", "|---|---|---|" + "---|" * (len(ARMS) + 2)]
    for e, name in parts.items():
        ids = [q for s, q in todo if s == e]
        z = {arm: np.array([full(q, P.change(sets[e, q]["S"], *c)[0] if (c := sets[e, q]["arms"][arm]) else sets[e, q]["S"]) for q in ids]) for arm in ARMS}
        d = R.boot(z["rule"] - z["alone"])
        abl.append(f"| {name} | {len(ids)} | {100 * np.mean([full(q, sets[e, q]['S']) for q in ids]):.1f} | " + " | ".join(f"{100 * v.mean():.1f}" for v in z.values()) + f" | {P.fmt(d)} | {b(z['gap'] - z['rule'])} |")
        if e == "wiki":
            verdicts.append(f"**C. PAIR SCORING MATTERS AT SCALE: {trial}{'PASS' if d[1] > 0 else 'FAIL'}**   part B, best pair minus best single passage {P.fmt(d)} (needs the interval above 0)")
    used = [done[P.key(p)] for v in B.values() for p in v[:2]]
    L += ["", *verdicts, *why, *abl, "", f"left out, original prompt too long: {len(long)}; repairs that did not fit: {back}; unfinished answers: {sum(x.get('finish') != 'stop' for x in used)}", "Rules: reports/WIKI_ANSWER_RULES.md"]
    out = R.REPORTS / f"WIKI_ANSWERS_{tag}{'_B' if a.part == 'B' else ''}{'_trial' if a.n else ''}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n" + "\n".join(L) + f"\n\n-> reports/{out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
