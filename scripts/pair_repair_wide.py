#!/usr/bin/env python3
"""Does PairRepair hold beyond HotpotQA? 2WikiMultiHopQA and MuSiQue (the 1,000-question sets released with HippoRAG), method frozen.
Starting system: hybrid search (BM25 + nomic-embed-text, reciprocal rank fusion), top 10. Reader prompt: unchanged from Phase 3 and 5.
Rules were fixed in reports/WIDE_TEST_RULES.md before any answer existed.
python scripts\\pair_repair_wide.py --check                              evidence only (needs Ollama for the embeddings the first time)
python scripts\\pair_repair_wide.py                                      full run, resumable (--n 5 for a trial)
python scripts\\pair_repair_wide.py --short --model llama3.1:8b          second model: before and after only"""
from __future__ import annotations

import argparse
import collections
import contextlib
import hashlib
import json
import re
import time
import urllib.request

import numpy as np

import pair_repair as P
import reproduce_ablation_paper as R

URL = "https://raw.githubusercontent.com/OSU-NLP-Group/HippoRAG/d5c8329422e0a0b834a15874545cb6a74b4f9b26/reproduce/dataset/"
FILES = {"2wikimultihopqa.json": "895cba294064df0c3302c76847b1fc08d99b5619f7663dfaa3b65cd780f1cac4", "2wikimultihopqa_corpus.json": "9d6e352952aafb18dab22bf8195039461321a44a949df902ae83bce134ad238a",
         "musique.json": "98ed4e21d3076532f6388d42320fb809599c63a0d8dffca8ece5e41922be6b46", "musique_corpus.json": "73157a03ce3f0b1a5673dd5dc12bb970c24976dbffc688af9eecdd758c97ffcb"}
SETS = {"2wikimultihopqa": "2WikiMultiHopQA", "musique": "MuSiQue"}
DATA = R.ROOT / "data" / "raw" / "hipporag_sets"
EMBED, K, POOL = "nomic-embed-text", 10, 30
LINK_W, COVER_W, TITLE_W = 2.5, 2.5, 0.2                                 # joint selection baseline; link and cover weights tuned on 500 HotpotQA questions, not on the sets tested here
ARMS = {"original": "hybrid search, top 10", "main": "PairRepair (MAIN)", "joint": "joint selection inside the top 30 (KNIT-like)", "next": "control: next search result", "ceiling": "ceiling: missing gold inserted"}
HALF = ("next", "ceiling")                                              # first 500 questions only


def fetch(name: str):
    p = DATA / name
    if not p.exists():
        DATA.mkdir(parents=True, exist_ok=True)
        print(f"downloading {name} ...", flush=True)
        urllib.request.urlretrieve(URL + name, p.with_suffix(".part"))
        p.with_suffix(".part").replace(p)
    if R.sha(p) != FILES[name]:
        raise SystemExit(f"[FAIL] hash mismatch for {p}; delete that file and rerun")
    return json.loads(p.read_text(encoding="utf-8"))


def load(name: str) -> tuple[P.Corpus, list[dict]]:
    """-> corpus, questions with gold passage ids and every accepted answer"""
    C = P.Corpus([(x["title"], x["text"]) for x in fetch(name + "_corpus.json")])
    out = []
    for x in fetch(name + ".json"):
        if "paragraphs" in x:
            gold = {C.id[p["title"], p["paragraph_text"].strip()] for p in x["paragraphs"] if p["is_supporting"]}
        else:
            gold = {C.first[t] for t, _ in x["supporting_facts"]}
        out.append({"id": x.get("_id") or x["id"], "q": x["question"], "gold": gold, "answers": [x["answer"], *x.get("answer_aliases", [])], "type": x.get("type") or x["id"][:4]})
    return C, out


def embed(host: str, texts: list[str]) -> np.ndarray:
    out = []
    for i in range(0, len(texts), 64):
        body = json.dumps({"model": EMBED, "input": texts[i: i + 64], "truncate": True}).encode()
        with urllib.request.urlopen(urllib.request.Request(host + "/api/embed", body, {"Content-Type": "application/json"}), timeout=600) as r:
            out += json.loads(r.read())["embeddings"]
        if len(texts) > 5000 and i and i % 3200 == 0:
            print(f"  embedded {i}/{len(texts)}", flush=True)
    v = np.array(out, np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def ranks(C: P.Corpus, Q: list[dict], name: str, host: str) -> tuple[list[list[int]], list[list[int]]]:
    """-> top 30 of BM25 and top 30 of hybrid search, for every question"""
    saved = R.TABLES / f"wide_ranks_{name}.json"                          # the search results themselves, so the test can be repeated without the embedding model
    if saved.exists():
        z = json.loads(saved.read_text(encoding="utf-8"))
        return z["bm25"], z["hybrid"]
    f = DATA / f"{name}_{EMBED}.npz"
    if f.exists():
        z = np.load(f)
        docs, qs = z["docs"], z["qs"]
    else:
        print(f"embedding {len(C.title)} passages of {SETS[name]} ...", flush=True)
        docs, qs = embed(host, [f"search_document: {t}\n{x}" for t, x in zip(C.title, C.text)]), embed(host, ["search_query: " + x["q"] for x in Q])
        np.savez(f, docs=docs, qs=qs)
    bm, hy = [], []
    for x, e in zip(Q, qs):
        a = np.argsort(-C.bm25(x["q"]), kind="stable")[:100]
        s = collections.Counter()
        for order in (a, np.argsort(-(docs @ e), kind="stable")[:100]):
            for r, j in enumerate(order):
                s[int(j)] += 1 / (60 + r + 1)
        bm.append([int(j) for j in a[:POOL]])
        hy.append([j for j, _ in sorted(s.items(), key=lambda t: (-t[1], t[0]))[:POOL]])
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.write_text(json.dumps({"bm25": bm, "hybrid": hy}), encoding="utf-8")
    return bm, hy


def joint(C: P.Corpus, question: str, pool: list[int], link_w: float = LINK_W, cover_w: float = COVER_W) -> list[int]:
    """KNIT-like baseline, my simplification of the graph stage of arXiv 2612.30020: from the search's own top 30, greedily choose the 10 passages with the best
    relevance + link structure (share of a spanning tree) + question-word coverage. Title links instead of KNIT's LLM-built graph, and no LLM call at the end."""
    w = {x: C.idf(x) for x in set(C.stems(question))}
    tot, qset = sum(w.values()) or 1.0, set(C.stems(question))
    rel = {j: 1 - r / (len(pool) - 1) + TITLE_W * bool(C.stems(C.title[j]) and set(C.stems(C.title[j])) <= qset) for r, j in enumerate(pool)}
    adj = {j: {i for i in pool if i in C.out[j] or j in C.out[i]} for j in pool}

    def value(S):
        left, trees = set(S), 0
        while left:
            stack, trees = [left.pop()], trees + 1
            while stack:
                n = adj[stack.pop()] & left
                left -= n
                stack += sorted(n)
        words = set().union(*(w.keys() & C.set[i] for i in S))
        return sum(rel[i] for i in S) + link_w * (len(S) - trees) / (K - 1) + cover_w * sum(w[x] for x in sorted(words)) / tot

    best = None
    pairs = [(i, j) for a, i in enumerate(pool) for j in pool[a + 1:]]
    for seed in (max(pairs, key=value), max((p for p in pairs if p[1] in adj[p[0]]), key=value, default=None)):
        if seed:
            S = list(seed)
            while len(S) < K:
                S.append(max((j for j in pool if j not in S), key=lambda j: value([*S, j])))
            if best is None or value(S) > value(best):
                best = S
    return sorted(best, key=pool.index)


def build_arm(arm: str, C: P.Corpus, x: dict, pool: list[int]) -> list[int]:
    S = pool[:K]
    if arm == "main":                                                    # exactly the version that passed Phase 5
        for j, i in P.pick("gap", C, x["q"], S):
            S = P.change(S, j, i)[0]
    elif arm == "joint":
        S = joint(C, x["q"], pool)
    elif arm == "next":
        S = P.change(S, pool[K])[0]
    elif arm == "ceiling":
        for j in sorted(x["gold"] - set(S)):
            d = max(k for k in range(len(S)) if S[k] not in x["gold"])
            S = [*S[:d], *S[d + 1:], j]
    return S


def template() -> tuple[str, str]:
    pre, _, post = R.parse_agent(next(v["prompt"] for v in R.load("hybrid").values() if v["prompt"]))
    head, n = re.subn(r"Question: .*\n\nEvidence:", "Question: <<Q>>\n\nEvidence:", pre, flags=re.S)
    if n != 1:
        raise SystemExit("[FAIL] the paper's prompt could not be split")
    return head, post


def prompt_of(t: tuple[str, str], C: P.Corpus, q: str, S: list[int]) -> str:
    return t[0].replace("<<Q>>", q) + R.join_passages([(f"title={C.title[i]!r}", C.text[i]) for i in S]) + t[1]


def best(fn, a: str, answers: list[str]) -> float:
    return float(max(fn(a, g) for g in answers))


def verdict(g: tuple) -> str:
    return "PASS" if g[1] > 0 and g[0] >= 2.0 else "FAIL"


def evidence_table(D: dict) -> str:
    L = ["## Evidence (share of questions with every gold passage among 10 passages)", "", "| dataset | starting search | before | next result | KNIT-like, top 30 only | best possible inside the top 30 | PairRepair | changed | added passage was outside the top 30 |", "|---|---|---|---|---|---|---|---|---|"]
    for name, (C, Q, bm, hy) in D.items():
        for lab, pools in (("BM25", bm), ("hybrid", hy)):
            A = {a: np.array([x["gold"] <= set(build_arm(a, C, x, p)) for x, p in zip(Q, pools)], float) for a in ("original", "next", "joint", "main")}
            top = np.mean([x["gold"] <= set(p) for x, p in zip(Q, pools)])
            new = [set(build_arm("main", C, x, p)) - set(p[:K]) for x, p in zip(Q, pools)]
            c = lambda a: f"{100 * A[a].mean():.1f}" + ("" if a == "original" else f" ({P.fmt(R.boot(A[a] - A['original']))})")
            L.append(f"| {SETS[name]} | {lab} | {c('original')} | {c('next')} | {c('joint')} | {100 * top:.1f} | {c('main')} | {100 * np.mean([bool(n) for n in new]):.0f}% | {100 * np.mean([bool(n - set(p)) for n, p in zip(new, pools)]):.0f}% |")
    return "\n".join(L) + "\n"


def run(D: dict, a) -> str:
    t, B, skipped = template(), {}, collections.Counter()
    arms = ("original", "main") if a.short else tuple(ARMS)
    for name, (C, Q, _, hy) in D.items():
        for n, (x, pool) in enumerate(zip(Q, hy)):
            base = prompt_of(t, C, x["q"], pool[:K])
            if len(base) / 3.5 > P.MAX_TOK:
                skipped[name] += 1                                       # the original prompt itself does not fit; the question is left out of every arm
                continue
            for arm in arms:
                if arm in HALF and n >= 500:
                    continue
                S = build_arm(arm, C, x, pool)
                p = prompt_of(t, C, x["q"], S)
                if len(p) / 3.5 > P.MAX_TOK:
                    S, p = pool[:K], base
                    skipped[name, arm] += 1
                B[name, arm, x["id"]] = {"S": S, "prompt": p, "key": hashlib.sha256(p.encode()).hexdigest()[:24]}
    order = sorted(B, key=lambda k: k[1] not in ("original", "main"))     # the main verdicts come first
    log = R.TABLES / f"wide_{re.sub(r'[^A-Za-z0-9.]', '_', a.model)}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    done, todo = {h: x for h, x in P.read_log(log, lambda x: x["key"]).items() if len(x.get("lp") or []) <= R.MAX_NEW}, {}    # one answer limit for every row
    for k in order:
        if B[k]["key"] not in done:
            todo.setdefault(B[k]["key"], k)
    print(f"{len(B)} prompts, calls to do {len(todo)}, already done {len(done)}", flush=True)
    t0 = time.perf_counter()
    with log.open("a", encoding="utf-8") if todo else contextlib.nullcontext() as f:
        if todo:
            f.write("\n" if log.stat().st_size else "")
        for i, (h, k) in enumerate(todo.items(), 1):
            done[h] = {"key": h, "data": k[0], "arm": k[1], "qid": k[2], **R.ask(a.host, a.model, "agent", B[k]["prompt"])}
            f.write(json.dumps(done[h], ensure_ascii=False) + "\n")
            f.flush()
            if done[h]["finish"] in ("length", "repeat_limit"):
                print(f"  [note] call {i}: the model did not finish its answer ({done[h]['finish']}); recorded, going on", flush=True)
            if i in (10, 50) or i % 200 == 0 or i == len(todo):
                el = time.perf_counter() - t0
                print(f"  {i}/{len(todo)}  {el / i:.1f} s per call  about {el / i * (len(todo) - i) / 3600:.1f} h left", flush=True)
    return report(D, B, done, skipped, arms, a)


def report(D, B, done, skipped, arms, a) -> str:
    small = "" if a.n >= 1000 else "TRIAL SIZE, NOT A RESULT: "
    L = [f"## Answers ({a.model}, hybrid search start, same reader prompt everywhere)", "", "| dataset | evidence | questions | all gold evidence | EM | F1 | EM change | wrong to right | right to wrong |", "|---|---|---|---|---|---|---|---|---|"]
    tail, passed = [], {}
    for name, (C, Q, _, hy) in D.items():
        X = {x["id"]: x for x in Q}
        val = lambda arm, ids, fn: np.array([best(fn, R.parse_answer("agent", done[B[name, arm, i]["key"]]["response"]), X[i]["answers"]) for i in ids])
        got = {}
        for arm in arms:
            ids = [i for i in X if (name, arm, i) in B]
            e, o = val(arm, ids, R.em), val("original", ids, R.em)
            got[arm] = (ids, e, o)
            cov = np.mean([X[i]["gold"] <= set(B[name, arm, i]["S"]) for i in ids])
            L.append(f"| {SETS[name]} | {ARMS[arm]} | {len(ids)} | {100 * cov:.1f} | {100 * e.mean():.1f} | {100 * val(arm, ids, R.f1).mean():.1f} | " + ("- | - | - |" if arm == "original" else f"{P.fmt(R.boot(e - o))} | {100 * np.mean(e > o):.1f}% | {100 * np.mean(e < o):.1f}% |"))
        ids, e, o = got["main"]
        g = R.boot(e - o)
        passed[name] = verdict(g)
        tail += ["", f"**{SETS[name]}: {small}{passed[name]}**   PairRepair EM change {P.fmt(g)} (needs the interval above 0 and at least +2.0)"]
        if "joint" in got:
            d = R.boot(e - got["joint"][1])
            tail.append(f"   PairRepair minus the KNIT-like baseline, EM: {P.fmt(d)} -> {'better' if d[1] > 0 else 'worse' if d[2] < 0 else 'no difference shown'}")
        b, c = (np.array([X[i]["gold"] <= set(B[name, arm, i]["S"]) for i in ids]) for arm in ("original", "main"))
        tail += [f"   {lab}: {int(m.sum())} questions, EM {100 * o[m].mean():.1f} -> {100 * e[m].mean():.1f}" for lab, m in (("evidence completed", ~b & c), ("already complete", b & c), ("still incomplete", ~b & ~c), ("lost a gold passage", b & ~c)) if m.any()]
        ty = np.array([X[i]["type"] for i in ids])
        tail.append("   by question type, EM change: " + ", ".join(f"{k} ({int((ty == k).sum())}) {100 * (e - o)[ty == k].mean():+.1f}" for k in sorted(set(ty))))
    n = sum(v == "PASS" for v in passed.values())
    L += tail + ["", f"**OVERALL: {small}{('NOT GENERAL', 'PARTLY GENERAL: ' + ', '.join(SETS[k] for k, v in passed.items() if v == 'PASS') + ' only', 'GENERAL to both sets')[n]}**"]
    use = {B[k]["key"]: B[k]["prompt"] for k in B}
    fin = collections.Counter(done[h].get("finish") for h in use)
    L += ["", f"left out because the original prompt does not fit: {sum(v for k, v in skipped.items() if isinstance(k, str))}; changes skipped because the prompt would not fit: {sum(v for k, v in skipped.items() if not isinstance(k, str))}; "
              f"prompts that look cut short: {sum(bool(done[h].get('ptok')) and done[h]['ptok'] < len(p) / 7 for h, p in use.items())}; largest prompt {max(done[h].get('ptok') or 0 for h in use)} tokens; length limit: {fin['length']}; aborted, scored as wrong: {fin['repeat_limit']}; unfinished answers per arm: " + (", ".join(f"{SETS[n]} {m} {v}" for (n, m), v in sorted(collections.Counter((k[0], k[1]) for k in B if done[B[k]['key']].get('finish') in ('length', 'repeat_limit')).items())) or "none"),
          "", "Scope: Wikipedia-based sets whose passages carry titles. Each corpus is the union of its questions' passages, not all of Wikipedia. The KNIT-like row is my simplification, not the published system."]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="evidence only, no answers")
    ap.add_argument("--short", action="store_true", help="before and after only, for a second model")
    ap.add_argument("--n", type=int, default=1000, help="questions per dataset")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--saved", action="store_true", help="use the saved answers only; Ollama is not needed")
    a = ap.parse_args()
    a.host = "" if a.saved else a.host
    need = [] if all((DATA / f"{s}_{EMBED}.npz").exists() or (R.TABLES / f"wide_ranks_{s}.json").exists() for s in SETS) else [EMBED]
    need += [] if a.check or a.saved else [a.model]
    if need:
        try:
            with urllib.request.urlopen(a.host + "/api/tags", timeout=10) as r:
                have = {m["name"].removesuffix(":latest") for m in json.loads(r.read())["models"]}
        except OSError as e:
            print(f"[FAIL] Ollama is not running: {e!r}")
            return 2
        for m in need:
            if m.removesuffix(":latest") not in have:
                print(f"[FAIL] missing model. Run: ollama pull {m}")
                return 2
    D = {}
    for s in SETS:
        C, Q = load(s)
        bm, hy = ranks(C, Q, s, a.host)
        D[s] = (C, Q[: a.n], bm[: a.n], hy[: a.n])
    text = evidence_table(D)
    print("\n" + text, flush=True)
    if not a.check:
        r = run(D, a)
        print("\n" + r)
        text += "\n" + r
    tag = re.sub(r"[^A-Za-z0-9.]", "_", a.model)
    out = R.REPORTS / ("WIDE_TEST_EVIDENCE.md" if a.check else f"WIDE_TEST_{tag}.md" if a.n >= 1000 else "WIDE_TEST_trial.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("# PairRepair beyond HotpotQA\n\n" + text, encoding="utf-8")
    print(f"-> {out.relative_to(R.ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
