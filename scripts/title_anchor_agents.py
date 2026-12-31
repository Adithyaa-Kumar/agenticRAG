#!/usr/bin/env python3
"""Title Anchors (arXiv 2612.36692, rebuilt) in the collection of the second agent study: against its agents, against PairRepair, and with PairRepair on top.
Rules: reports/TITLE_ANCHOR_AGENTS_RULES.md, fixed before the run. Needs scripts/equal_passages.py to have been run (embeddings and saved answers).
Needs once, in its own environment so that the main one stays as it is:
    python -m venv C:\\agenticRAG\\.venv-names
    C:\\agenticRAG\\.venv-names\\Scripts\\python.exe -m pip install "spacy==3.8.*"
    C:\\agenticRAG\\.venv-names\\Scripts\\python.exe -m spacy download en_core_web_sm
python scripts\\title_anchor_agents.py --check      evidence only, no reader model
python scripts\\title_anchor_agents.py --rest 2 --max-temp 78      answers, resumable (--n 5 for a trial)"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time

import numpy as np

import equal_passages as E
import pair_repair as P
import reproduce_ablation_paper as R
import title_anchor_compare as T
from wiki_answers import append, cool, progress

ROWS = ("main_system", "baseline_b", "baseline_a")
ARMS = {"plain": "plain RAG", "plain+": "plain RAG + PairRepair", "own": "{}", "own+": "{} + PairRepair", "walk": "Title Anchors", "walk+": "Title Anchors + PairRepair"}
DEEP = 40


def names(texts: list[str]) -> list[list[str]]:
    f = E.DATA / "names.json"
    if not f.exists():
        py = next((p for p in (R.ROOT.parent / ".venv-names" / "Scripts" / "python.exe", R.ROOT.parent / ".venv-names" / "bin" / "python") if p.exists()), None)
        if py is None:
            raise SystemExit("[FAIL] the environment for spaCy is missing. Run the three lines at the top of scripts/title_anchor_agents.py, then this command again.")
        src = E.DATA / "texts.json"
        src.write_text(json.dumps(texts), encoding="utf-8")
        if subprocess.run([str(py), str(R.ROOT / "scripts" / "find_names.py"), str(src), str(f)], env=os.environ | {"OMP_NUM_THREADS": "2"}).returncode:
            raise SystemExit("[FAIL] finding names stopped with an error, see above")
        src.unlink()
    z = json.loads(f.read_text(encoding="utf-8"))
    if len(z) != len(texts):
        raise SystemExit(f"[FAIL] {f} does not belong to this collection; delete it and rerun")
    return [sorted({e for x, kind in d if kind not in T.SKIP and len(e := T.norm(x)) > 1}) for d in z]


def walks(ids: list[str], titles: list[str], texts: list[str], questions: list[str], docs: np.ndarray, qs: dict) -> dict[str, list[int]]:
    """question -> best 40 passages of the walk, saved after the first time"""
    f = R.TABLES / "title_anchor_agents_walk.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    z = names([f"{t}\n{x}" for t, x in zip(titles, texts)] + questions)
    G, out, t0 = T.Walk(titles, z[: len(titles)]), {}, time.perf_counter()
    print(f"walking: {len(titles)} passages, {len(G.id)} names, {len(G.d)} mentions, {len(G.ud) - len(G.d)} title anchors", flush=True)
    for m, (q, e) in enumerate(zip(ids, z[len(titles):]), 1):
        out[q] = G.rank(docs @ qs[q], e, DEEP)
        progress(m, len(ids), t0, "question")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.with_suffix(".part").write_text(json.dumps(out), encoding="utf-8")
    f.with_suffix(".part").replace(f)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="evidence only")
    ap.add_argument("--n", type=int, default=0, help="first n questions, for a trial")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--rest", type=float, default=0, help="seconds of rest after every call, against heat")
    ap.add_argument("--max-temp", type=int, default=0, help="wait when the GPU reaches this temperature in C")
    ap.add_argument("--saved", action="store_true", help="use saved answers only")
    a = ap.parse_args()
    host, tag, trial = "" if a.saved else a.host, re.sub(r"[^A-Za-z0-9.]", "_", a.model), "TRIAL SIZE, NOT A RESULT: " if a.n else ""
    b, s = lambda d: P.fmt(R.boot(d)), lambda v: f"{100 * np.mean(v):.1f}"
    log = E.logs()
    count, art, gold = E.questions()
    pieces = [(f"{t}_{k}", t, x) for t, text in art.items() for k, x in enumerate(E.cut(text))]
    if (count, len(art), len(pieces)) != E.SIZE:
        raise SystemExit("[FAIL] NOT VALID: this is not the collection of that study. Send me this output.")
    if not (E.DATA / "all-minilm.npz").exists():
        raise SystemExit("[FAIL] all-minilm.npz is missing; run python scripts\\equal_passages.py --check first")
    at = {n: i for i, (n, _, _) in enumerate(pieces)}
    titles, texts = [t for _, t, _ in pieces], [x for _, _, x in pieces]
    every = sorted(log["baseline_a"])
    ask = {q: log["baseline_a"][q]["question"] for q in every}
    z = np.load(E.DATA / "all-minilm.npz")
    docs, qs = z["docs"], dict(zip(z["ids"].tolist(), z["qs"]))
    top = walks(every, titles, texts, [ask[q] for q in every], docs, qs)
    print("building the link index, a minute or two ...", flush=True)
    C = P.Corpus(list(zip(titles, texts)))
    ids, S = every[: a.n or None], {}
    for q in ids:
        five = E.held(log["baseline_a"][q], at)
        long = [*five, *(i for i in (int(i) for i in np.argsort(-(docs @ qs[q]), kind="stable")[:DEEP]) if i not in five)]     # as in equal_passages.py, so its saved answers are found again
        for y in ROWS:
            own = E.held(log[y][q], at)
            v = {"plain": long[: len(own)], "own": own, "walk": top[q][: len(own)]}
            S[y, q] = v | {k + "+": E.repair(C, ask[q], x) for k, x in v.items()}
            if len({len(x) for x in S[y, q].values()}) != 1:
                raise SystemExit("[FAIL] the arms do not have the same size")
    full = {(y, k): np.array([gold[q] <= {titles[i] for i in S[y, q][k]} for q in ids], float) for y in ROWS for k in ARMS}
    L = [f"# Title Anchors, PairRepair and the agents of the second study ({'evidence only' if a.check else a.model})", "", f"{len(ids)} questions, {len(pieces)} passages of 100 words, every arm in a row with the same number of passages.", "",
         "## Complete evidence, percent of questions", "", "| passages as in | plain RAG | + PairRepair | their system | + PairRepair | Title Anchors | + PairRepair | Title Anchors minus their system | plain + PairRepair minus Title Anchors | PairRepair on Title Anchors |", "|---|---|---|---|---|---|---|---|---|---|"]
    for y in ROWS:
        g = lambda k: full[y, k]
        L.append(f"| {E.SYSTEMS[y][0]} | {' | '.join(s(g(k)) for k in ARMS)} | {b(g('walk') - g('own'))} | {b(g('plain+') - g('walk'))} | {b(g('walk+') - g('walk'))} |")
    if not a.check:
        y, label = ROWS[0], E.SYSTEMS[ROWS[0]][0]
        p = {(q, k): E.PROMPT.format(question=ask[q], context="\n\n".join(f"[{titles[i]}] {texts[i]}" for i in S[y, q][k])) for q in ids for k in ARMS}
        keep = [q for q in ids if all(len(p[q, k]) / 3.5 <= P.MAX_TOK for k in ARMS)]                            # left out of every arm otherwise
        out = R.TABLES / f"equal_passages_{tag}.jsonl"
        done = P.read_log(out, lambda x: x["key"])
        todo = {P.key(p[q, k]): (q, k) for q in keep for k in ARMS if P.key(p[q, k]) not in done}
        old = sum(k in ("plain", "plain+", "own", "own+") for _, k in todo.values())
        print(f"{len(keep)} questions, {len(ids) - len(keep)} too long, calls to do {len(todo)}, of them {old} for arms that should already be saved", flush=True)
        t0 = time.perf_counter()
        for m, (h, (q, k)) in enumerate(todo.items(), 1):
            done[h] = {"key": h, "system": y, "arm": k, "qid": q, **R.ask(host, a.model, "text", p[q, k])}
            append(out, done[h], m == 1)
            progress(m, len(todo), t0, "call")
            if (a.rest or a.max_temp) and m < len(todo):
                cool(a.rest, a.max_temp)
        M = {n: {k: np.array([fn(done[P.key(p[q, k])]["response"].strip(), log[y][q]["gold_answer"]) for q in keep]) for k in ARMS} for n, fn in (("EM", R.em), ("F1", R.f1))}
        e = M["EM"]
        a1, a2, a3 = (R.boot(e[i] - e[j]) for i, j in (("walk", "own"), ("plain+", "walk"), ("walk+", "walk")))
        L += ["", f"## Answers, {len(keep)} questions, passages as in the {label}", "", "| evidence | EM | F1 | EM against plain RAG |", "|---|---|---|---|", *(f"| {v.format(label)} | {s(e[k])} | {s(M['F1'][k])} | {'' if k == 'plain' else b(e[k] - e['plain'])} |" for k, v in ARMS.items()), "",
              f"**A1. TITLE ANCHORS AGAINST THE {label.upper()}: {trial}{E.side(a1)}**   EM {P.fmt(a1)}",
              f"**A2. PLAIN RAG + PAIRREPAIR AGAINST TITLE ANCHORS: {trial}{E.side(a2)}**   EM {P.fmt(a2)}",
              f"**A3. PAIRREPAIR IMPROVES TITLE ANCHORS: {trial}{'PASS' if a3[0] >= E.BAR and a3[1] > 0 else 'FAIL'}**   EM {P.fmt(a3)} (needs at least +{E.BAR}, interval above 0)"]
    L += ["", "Rules: reports/TITLE_ANCHOR_AGENTS_RULES.md"]
    f = R.REPORTS / f"TITLE_ANCHOR_AGENTS_{'evidence' if a.check else tag}{'_trial' if a.n else ''}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n" + "\n".join(L) + f"\n\n-> reports/{f.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
