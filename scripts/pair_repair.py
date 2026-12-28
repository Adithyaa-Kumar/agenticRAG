#!/usr/bin/env python3
"""PairRepair: a repair stage for the evidence of any RAG system, tested on the released systems of arXiv:2606.21553.
1 link index    passage A links to B when A's text names B's title (built once, no LLM)
2 candidates    passages linked, in either direction, to what the system already retrieved
3 pair score    how much of the question a candidate covers TOGETHER with the passage it is linked to
4 gap check     change nothing unless that pair covers more of the question than the best linked pair already held
5 one change    add the best candidate, or swap it for the last passage when the evidence is already full
6 reader        the paper's agent prompt, unchanged, for every arm
Ablation: the same without step 4 (always change).
Second version: a logistic ranker picks the candidate and may decide to change nothing (trained on the explored half only).
Rules were fixed in reports/PHASE4_PROPOSAL.md (with its amendment) before any run.
python scripts\\pair_repair.py --check     evidence only, no model        python scripts\\pair_repair.py     full run, resumable (--n 5 for a trial)"""
from __future__ import annotations

import argparse
import collections
import contextlib
import json
import math
import re
import time
import urllib.request
from pathlib import Path

import numpy as np

import reproduce_ablation_paper as R

URL = "https://media.githubusercontent.com/media/sherozshaikh/agentic-rag-eval/" + R.COMMIT + "/data/{}.parquet"
FILES = {"processed/passages": "15a0f6f4ade43666f3fffabc9d2c12c07ac067dac0eb09d37d48287f1ef0c4ee",
         "subsets/train_subset": "976a5fd5c426a21d9bddb70c21145a5166cf1547938d0f647633ef402c2fa9b1"}
STOP = set("a an the of in on at to for and or is was are were be been by with from as that which who whom whose what when where how did do does it its this these those has have had both same than more between s also not".split())
BUDGET, HUB, GATE, MAX_TOK = 10, 60, 0.2, 3800                                                    # passage limit; a passage named by more than HUB others is not followed backwards; ranker gate; estimated prompt tokens that still fit Ollama's 4096 window


def fetch(name: str) -> Path:
    p = R.DATA / (name.split("/")[1] + ".parquet")
    if not p.exists():
        R.DATA.mkdir(parents=True, exist_ok=True)
        print(f"downloading {p.name} ...", flush=True)
        urllib.request.urlretrieve(URL.format(name), p.with_suffix(".part"))
        p.with_suffix(".part").replace(p)
    if R.sha(p) != FILES[name]:
        raise SystemExit(f"[FAIL] hash mismatch for {p}; delete that file and rerun")
    return p


def words(s: str) -> list[str]:
    return re.findall(r"\w+", s.lower())


class Corpus:
    """Passages, their link index and a BM25 index."""

    def __init__(self, passages: list[tuple[str, str]]):
        import snowballstemmer
        self.title, self.text = [t for t, _ in passages], [x for _, x in passages]
        self._stem, self._sw = {}, snowballstemmer.stemmer("english")
        self.id = {}
        for i, (t, x) in enumerate(passages):
            self.id.setdefault((t, x.strip()), i)
        self.first = {}
        for i, t in enumerate(self.title):
            self.first.setdefault(t, i)
        names = collections.defaultdict(list)
        for i, t in enumerate(self.title):
            k = tuple(words(re.sub(r"\s*\([^)]*\)$", "", t)))
            if len(k) > 1 or (k and len(k[0]) > 4):
                names[k].append(i)
        self.names = dict(names)
        self.out = [self.named_in(x) - {i} for i, x in enumerate(self.text)]
        self.inn = [set() for _ in passages]
        for i, o in enumerate(self.out):
            for j in o:
                self.inn[j].add(i)
        toks = [self.stems(t + " " + x) for t, x in passages]
        self.set = [set(t) for t in toks]
        self.df = collections.Counter(w for s in self.set for w in s)
        self.post, n, avg = collections.defaultdict(list), len(toks), sum(map(len, toks)) / len(toks)
        for i, t in enumerate(toks):
            for w, c in collections.Counter(t).items():
                self.post[w].append((i, c * 2.5 / (c + 1.5 * (0.25 + 0.75 * len(t) / avg))))
        self.post = {w: (np.array([i for i, _ in v]), np.array([x for _, x in v])) for w, v in self.post.items()}
        self.n, self._cand = n, {}

    def stems(self, s: str) -> list[str]:
        w = [x for x in words(s) if x not in STOP]
        for x in w:
            if x not in self._stem:
                self._stem[x] = self._sw.stemWord(x)
        return [self._stem[x] for x in w]

    def named_in(self, s: str) -> set[int]:
        w, o = words(s), set()
        for a in range(len(w)):
            for b in range(a + 1, min(a + 12, len(w)) + 1):
                o.update(self.names.get(tuple(w[a:b]), ()))
        return o

    def idf(self, w: str) -> float:
        return math.log(1 + self.n / (1 + self.df[w]))

    def bm25(self, q: str) -> np.ndarray:
        s = np.zeros(self.n)
        for w in set(self.stems(q)):
            if w in self.post:
                i, v = self.post[w]
                s[i] += math.log(1 + (self.n - len(i) + 0.5) / (len(i) + 0.5)) * v
        return s


# ---- the method ----
def candidates(C: Corpus, question: str, S: list[int]) -> tuple[list[dict], float]:
    """Linked passages not yet held, best partner first, plus the coverage of the best linked pair already held. No gold labels are used here."""
    memo = (question, tuple(S))
    if memo in C._cand:
        return C._cand[memo]
    w = {x: C.idf(x) for x in set(C.stems(question))}
    tot = sum(w.values()) or 1.0

    hit = {}

    def cov(*ids):
        for i in ids:
            if i not in hit:
                hit[i] = w.keys() & C.set[i]
        return sum(w[x] for x in sorted(set().union(*(hit[i] for i in ids)))) / tot

    links = collections.defaultdict(list)
    for i in dict.fromkeys(S):
        for j in C.out[i] | (C.inn[i] if len(C.inn[i]) <= HUB else set()):
            if j not in S:
                links[j].append(i)
    held = max((cov(i, j) for i in S for j in S if i < j and (j in C.out[i] or i in C.out[j])), default=0.0)
    named, all_s, bm, out = C.named_in(question), cov(*S), C.bm25(question), []
    for j in sorted(links):
        pair = [cov(i, j) for i in links[j]]
        i, p = links[j][int(np.argmax(pair))], max(pair)
        ci, cj = cov(i), cov(j)
        out.append({"j": j, "partner": i, "pair": p, "alone": cj,
                    "x": [p, p - held, p - ci, p - cj, ci, cj, len(links[j]), j in C.out[i], i in C.out[j], S.index(i), j in named, i in named,
                          min(len(C.inn[j]), 50), min(len(C.out[i]), 30), bm[j], held, all_s, cov(*S, j) - all_s, len(links), len(S)]})
    if len(C._cand) > 4:
        C._cand.clear()
    C._cand[memo] = out, held
    return out, held


def change(S: list[int], j: int, partner: int | None = None) -> tuple[list[int], int | None]:
    """-> (new evidence, position dropped). Adds j at the end; when the evidence is full, the last passage that is not j's partner leaves."""
    if len(S) < BUDGET:
        return [*S, j], None
    d = max((k for k in range(len(S)) if S[k] != partner), default=len(S) - 1)
    return [*S[:d], *S[d + 1:], j], d


def pick(arm: str, C: Corpus, question: str, S: list[int], ranker=None, missing: list[int] = ()) -> list[tuple[int, int | None]]:
    """Which passages an arm adds: [(passage, partner)]; empty = no change."""
    if arm == "ceiling":                                                 # diagnostic only: the missing gold passages themselves
        return [(j, None) for j in missing]
    if arm == "bm25":
        s = C.bm25(question)
        return [(next(int(j) for j in np.argsort(-s, kind="stable")[: len(S) + 1] if j not in S), None)]
    cand, held = candidates(C, question, S)
    if not cand:
        return []
    if arm == "ranker":
        p = ranker.predict_proba(np.array([c["x"] for c in cand], float))[:, 1]
        k = int(np.argmax(p))
        return [(cand[k]["j"], cand[k]["partner"])] if p[k] >= GATE else []
    c = max(cand, key=lambda c: c["alone" if arm == "alone" else "pair"])
    return [] if arm == "gap" and c["pair"] <= held else [(c["j"], c["partner"])]


def train(C: Corpus, ev: dict, gold: dict, ids: list[str]):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    X, y = [], []
    for s in ev:
        for q in ids:
            for c in candidates(C, *ev[s][q])[0]:
                X.append(c["x"])
                y.append(C.title[c["j"]] in gold[q])
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(np.array(X, float), y)


# ---- data ----
ARMS = {"gap": "PairRepair (MAIN)", "rule": "ablation: no gap check", "ranker": "trained ranker + gate", "bm25": "control: next BM25 passage", "alone": "control: link scored alone", "ceiling": "ceiling: missing gold inserted"}
SMALL = ("bm25", "alone", "ceiling")                                     # first sample only
NAMES = {"plain": "plain RAG", "agent": "best agent"}


def evidence(C: Corpus, system: str, prompt: str) -> tuple[list[tuple[str, str]], list[int]]:
    """-> passages as printed in the prompt, and their corpus ids"""
    ps = R.parse_plain(prompt)[0] if system == "baseline" else R.parse_agent(prompt)[1]
    return ps, [C.id[(h if system == "baseline" else R.agent_head(h)), t.strip()] for h, t in ps]


def corpus() -> tuple[Corpus, dict[str, set[str]]]:
    import duckdb
    rows = duckdb.sql(f"select title, text from read_parquet('{fetch('processed/passages').as_posix()}')").fetchall()
    gold = duckdb.sql(f"select question_id, supporting_facts.title from read_parquet('{fetch('subsets/train_subset').as_posix()}')").fetchall()
    print("building the link index ...", flush=True)
    return Corpus(rows), {q: set(t) for q, t in gold}


def full(C: Corpus, gold: set[str], S) -> float:
    return float(gold <= {C.title[i] for i in S})


def fmt(t) -> str:
    return f"{t[0]:+.1f} [{t[1]:.1f}, {t[2]:.1f}]"


def check(C: Corpus, gold: dict, ranker, questions: dict) -> str:
    """Evidence only, all ten released systems, held-out half. The ranker saw two of them (baseline, hybrid), on other questions."""
    L = ["## Evidence repair on ten released systems (held-out half, 2,500 questions, no model)", "", "share of questions with all gold evidence. Limit 10 passages: a system holding fewer gets one more, a full one swaps one, so compare every method with the BM25 column (same size)", "",
         "| system | before | next BM25 passage (control) | link scored alone | no gap check | PairRepair (main) | trained ranker + gate | questions changed: no gap check / main / ranker |", "|---|---|---|---|---|---|---|---|"]
    ids = R.held_out(questions)["held out"]
    for s in R.SYSTEMS:
        d, before, after, moved = R.load(s), [], collections.defaultdict(list), collections.Counter()
        for q in ids:
            if not d[q]["prompt"]:
                continue
            S = evidence(C, s, d[q]["prompt"])[1]
            before.append(full(C, gold[q], S))
            for arm in ("bm25", "alone", "rule", "gap", "ranker"):
                T = S
                for j, i in pick(arm, C, questions[q], S, ranker):
                    T, moved[arm] = change(T, j, i)[0], moved[arm] + 1
                after[arm].append(full(C, gold[q], T))
        b, n = np.array(before), len(before)
        cell = lambda a: f"{100 * np.mean(after[a]):.1f} ({fmt(R.boot(np.array(after[a]) - b))})"
        L.append(f"| {s} | {100 * b.mean():.1f} | " + " | ".join(cell(a) for a in ("bm25", "alone", "rule", "gap", "ranker")) + f" | {100 * moved['rule'] / n:.0f}% / {100 * moved['gap'] / n:.0f}% / {100 * moved['ranker'] / n:.0f}% |")
        print(L[-1], flush=True)
    return "\n".join(L) + "\n"


# ---- the run ----
def build(C: Corpus, gold: dict, ranker, samples, data, base) -> dict:
    """(arm, system, question) -> {"S": evidence ids, "prompt": str or None}; None = unchanged, the Phase 3 answer is reused."""
    out = {}
    for n, ids in enumerate(samples):
        for q in ids:
            question = R.parse_plain(data["plain"][q]["prompt"])[1]
            pre, _, post = R.parse_agent(data["agent"][q]["prompt"])
            for s, system in R.EVIDENCE.items():
                ps, S = evidence(C, system, data[s][q]["prompt"])
                ps = [(f"title={h!r}", t) for h, t in ps] if s == "plain" else ps
                out["original", s, q] = {"S": S, "prompt": None}
                miss = [C.first[t] for t in sorted(gold[q] - {C.title[i] for i in S}) if t in C.first]
                for arm in ARMS:
                    if arm in SMALL and n:
                        continue
                    T, P = list(S), list(ps)
                    tok = float(base[s, "agent", q]["ptok"] or len(pre + R.join_passages(ps) + post) / 3.5)    # an aborted answer has no token count
                    for j, i in pick(arm, C, question, S, ranker, miss):
                        T2, d = change(T, j, i)
                        P2 = [x for k, x in enumerate(P) if k != d] + [(f"title={C.title[j]!r}", C.text[j])]
                        tok2 = tok + (len(C.text[j]) + 40 - (len(P[d][1]) if d is not None else 0)) / 3
                        if tok2 <= MAX_TOK:
                            T, P, tok = T2, P2, tok2
                        else:
                            out["skipped", s, q, arm] = True
                    out[arm, s, q] = {"S": T, "prompt": None if T == S else pre + R.join_passages(P) + post, "tok": tok}
    return out


def key(prompt: str) -> str:
    import hashlib
    return hashlib.sha256(prompt.encode()).hexdigest()[:24]


def read_log(p: Path, k) -> dict:
    out = {}
    for line in p.read_text(encoding="utf-8").splitlines() if p.exists() else []:
        try:
            x = json.loads(line)
            out[k(x)] = x
        except (json.JSONDecodeError, KeyError):
            continue                                                     # a line cut off by a crash is asked again
    return out


def run(C: Corpus, gold: dict, ranker, a) -> str:
    tag = re.sub(r"[^A-Za-z0-9.]", "_", a.model)
    tables = R.TABLES
    base = read_log(tables / f"swap_2606_21553_{tag}.jsonl", lambda x: (x["evidence"], x["prompt"], x["qid"]))
    samples, prompts, data = R.plan(500)
    lost = sum((s, "agent", q) not in base for ids in samples for q in ids for s in R.EVIDENCE)
    if lost:
        raise SystemExit(f"[FAIL] {lost} Phase 3 answers are missing from {tables}. Run scripts/reproduce_ablation_paper.py first.")
    samples = [ids[: a.n] for ids in samples]
    B = build(C, gold, ranker, samples, data, base)
    jobs = [(arm, s, q) for arm in ARMS for s in R.EVIDENCE for ids in samples for q in ids if B.get((arm, s, q), {}).get("prompt")]
    rep = [("repeat", s, q) for q in samples[0][:200] for s in R.EVIDENCE]    # yesterday's prompts asked again: measures drift of the model server
    for _, s, q in rep:
        B["repeat", s, q] = {"S": B["original", s, q]["S"], "prompt": prompts[q][s, "agent"]}
    log = tables / f"pair_repair_{tag}.jsonl"
    done, todo = read_log(log, lambda x: x["key"]), {}
    for j in jobs + rep:
        k = key(B[j]["prompt"])
        if k not in done:
            todo.setdefault(k, j)                                        # arms that build the same prompt share one answer
    print(f"{len(samples)} samples x {len(samples[0])} questions; {len(jobs) + len(rep)} prompts, calls to do {len(todo)}, already done {len(done)}", flush=True)
    t0 = time.perf_counter()
    with log.open("a", encoding="utf-8") if todo else contextlib.nullcontext() as f:
        if todo:
            f.write("\n" if log.stat().st_size else "")
        for i, (k, j) in enumerate(todo.items(), 1):
            done[k] = {"key": k, "arm": j[0], "system": j[1], "qid": j[2], **R.ask(a.host, a.model, "agent", B[j]["prompt"])}
            f.write(json.dumps(done[k], ensure_ascii=False) + "\n")
            f.flush()
            if i in (10, 50) or i % 200 == 0 or i == len(todo):
                el = time.perf_counter() - t0
                print(f"  {i}/{len(todo)}  {el / i:.1f} s per call  about {el / i * (len(todo) - i) / 3600:.1f} h left", flush=True)
    return report(C, gold, samples, data, base, B, done, a.model)


def verdict(agent: tuple, plain: tuple) -> str:
    """Fixed in reports/PHASE4_PROPOSAL.md: agent interval above 0, gain at least +2.0, plain gain above 0."""
    return "SURVIVES" if agent[1] > 0 and agent[0] >= 2.0 and plain[0] > 0 else "KILLED"


def report(C, gold, samples, data, base, B, done, model) -> str:
    ids = [q for s in samples for q in s]
    ref = {q: data["agent"][q]["gold"] for q in ids}
    small = "" if len(samples[0]) >= 500 else "TRIAL SIZE, NOT A RESULT: "

    def ans(arm, s, q):
        r = B[arm, s, q]
        return R.parse_answer("agent", (done[key(r["prompt"])] if r["prompt"] else base[s, "agent", q])["response"])

    def score(arm, s, qs, fn=R.em):
        return np.array([fn(ans(arm, s, q), ref[q]) for q in qs])

    L = [f"## Answers after evidence repair ({model}, {len(samples)} samples x {len(samples[0])} held-out questions, same agent prompt everywhere)", "",
         "| system | evidence | all gold evidence | EM | F1 | contains | EM change | wrong to right | right to wrong | questions changed |", "|---|---|---|---|---|---|---|---|---|---|"]
    gain, cov = {}, {}
    for s in R.EVIDENCE:
        o = score("original", s, ids)
        for arm in ("original", "gap", "rule", "ranker"):
            e = score(arm, s, ids)
            cov[arm, s] = np.array([full(C, gold[q], B[arm, s, q]["S"]) for q in ids])
            gain[arm, s] = e - o
            L.append(f"| {NAMES[s]} | {ARMS.get(arm, arm)} | {100 * cov[arm, s].mean():.1f} | {100 * e.mean():.1f} | {100 * score(arm, s, ids, R.f1).mean():.1f} | {100 * score(arm, s, ids, R.contains).mean():.1f} | "
                     + ("- | - | - | - |" if arm == "original" else f"{fmt(R.boot(e - o))} | {100 * np.mean(e > o):.1f}% | {100 * np.mean(e < o):.1f}% | {100 * np.mean([B[arm, s, q]['prompt'] is not None for q in ids]):.0f}% |"))
    g = {k: R.boot(v) for k, v in gain.items()}
    v = verdict(g["gap", "agent"], g["gap", "plain"])
    L += ["", f"**1. PAIRREPAIR, MAIN VERSION: {small}{v}**   best agent {fmt(g['gap', 'agent'])} (needs the interval above 0 and at least +2.0), plain RAG {fmt(g['gap', 'plain'])} (needs more than 0)"]
    w = {s: R.boot(gain["ranker", s], tail=1.25) for s in R.EVIDENCE}
    beats = R.boot(np.concatenate([(gain["ranker", s] - gain["gap", s])[None] for s in R.EVIDENCE]).mean(0))
    L += ["", f"**2. TRAINED RANKER: {small}{verdict(w['agent'], w['plain'])} on the same bar with a stricter 97.5% interval**   best agent {fmt(w['agent'])}, plain RAG {fmt(w['plain'])}",
          f"   ranker minus main version, both systems averaged: {fmt(beats)}; {'better than the main version' if beats[1] > 0 else 'not shown to be better than the main version'}"]
    d = R.boot(score("gap", "plain", ids) - score("original", "agent", ids))
    L += ["", f"Added after the run, descriptive only: plain RAG with PairRepair minus the paper's best agent without it, same prompt: {fmt(d)}"]
    # first sample: controls
    q1 = samples[0]
    L += ["", f"### Controls and ceiling (first sample, {len(q1)} questions)", "", "The ablation and the two controls always change exactly one passage, so the last column compares like with like.", "", "| system | evidence | all gold evidence | EM | EM change | no-gap-check version minus this |", "|---|---|---|---|---|---|"]
    dc = {}
    for s in R.EVIDENCE:
        o, r = score("original", s, q1), score("rule", s, q1)
        for arm in ("original", "gap", "rule", *SMALL):
            e = score(arm, s, q1)
            c = np.array([full(C, gold[q], B[arm, s, q]["S"]) for q in q1])
            dc[arm, s] = c
            L.append(f"| {NAMES[s]} | {ARMS.get(arm, arm)} | {100 * c.mean():.1f} | {100 * e.mean():.1f} | {'-' if arm == 'original' else fmt(R.boot(e - o))} | {'-' if arm in ('original', 'gap', 'rule', 'ceiling') else fmt(R.boot(r - e))} |")
    pa = {s: R.boot(dc["rule", s] - dc["alone", s]) for s in R.EVIDENCE}
    L += ["", f"**3. DOES SCORING PAIRS MATTER FOR THE EVIDENCE? {small}{'YES' if all(p[1] > 0 for p in pa.values()) else 'NOT SHOWN'}**   no-gap-check version minus link scored alone, all gold evidence: best agent {fmt(pa['agent'])}, plain RAG {fmt(pa['plain'])}"]
    # does better evidence become a better answer
    L += ["", "### Does better evidence become a better answer? (main version)", "", "| system | what the change did | questions | EM before | EM after |", "|---|---|---|---|---|"]
    for s in R.EVIDENCE:
        o, e, b, c = score("original", s, ids), score("gap", s, ids), cov["original", s], cov["gap", s]
        for lab, m in (("completed the evidence", (b < 1) & (c == 1)), ("evidence was already complete", (b == 1) & (c == 1)), ("still incomplete", (b < 1) & (c < 1)), ("lost a gold passage", (b == 1) & (c < 1))):
            if m.any():
                L.append(f"| {NAMES[s]} | {lab} | {int(m.sum())} | {100 * o[m].mean():.1f} | {100 * e[m].mean():.1f} |")
    # health
    qs = [(s, q) for s in R.EVIDENCE for q in q1[:200]]
    d = R.boot([R.em(ans("repeat", s, q), ref[q]) - R.em(ans("original", s, q), ref[q]) for s, q in qs])
    same = np.mean([R.norm(ans("repeat", s, q)) == R.norm(ans("original", s, q)) for s, q in qs])
    new = {key(r["prompt"]): r["tok"] for k, r in B.items() if k[0] in ARMS and r["prompt"]}
    L += ["", f"drift check, {len(qs)} Phase 3 prompts asked again: same answer {100 * same:.0f}%, EM {fmt(d)}" + (" WARNING: the server changed; do not trust the comparison" if d[1] > 0 or d[2] < 0 else ""),
          f"changes skipped because the prompt would not fit: {sum(k[0] == 'skipped' for k in B)}; prompts that look cut short: {sum(abs(done[k]['ptok'] - 4096) < 130 or done[k]['ptok'] < 0.6 * t for k, t in new.items() if done[k].get('ptok'))}; answers stopped by the length limit: {sum(done[k].get('finish') == 'length' for k in new)}; answers aborted by the repeat limit, scored as wrong: {sum(done[k].get('finish') == 'repeat_limit' for k in new)}",
          "", "Scope: one model, one dataset, one paper's systems. The corpus is the paper's 46,319 passages, not all of Wikipedia. Gold labels are used only for scoring, for training the ranker on other questions, and in the ceiling row."]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="evidence only, ten systems, no model")
    ap.add_argument("--n", type=int, default=500, help="questions per sample (3 samples)")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--saved", action="store_true", help="use the saved answers only; Ollama is not needed")
    a = ap.parse_args()
    a.host = "" if a.saved else a.host
    if not a.check and not a.saved:
        try:
            with urllib.request.urlopen(a.host + "/api/tags", timeout=10) as r:
                names = [m["name"] for m in json.loads(r.read())["models"]]
        except OSError as e:
            print(f"[FAIL] Ollama is not running: {e!r}")
            return 2
        if a.model not in names:
            print(f"[FAIL] model {a.model} is not installed; found {names}")
            return 2
    C, gold = corpus()
    data = {s: R.load(system) for s, system in R.EVIDENCE.items()}
    questions = {q: R.parse_plain(x["prompt"])[1] for q, x in data["plain"].items() if x["prompt"]}
    print("training the ranker on the explored half ...", flush=True)
    ex = [q for q in R.held_out(data["agent"])["explored"] if q in questions and data["agent"][q]["prompt"]]
    ranker = train(C, {s: {q: (questions[q], evidence(C, system, data[s][q]["prompt"])[1]) for q in ex} for s, system in R.EVIDENCE.items()}, gold, ex)
    text = check(C, gold, ranker, questions) if a.check else run(C, gold, ranker, a)
    out = R.REPORTS / ("PAIR_REPAIR_EVIDENCE.md" if a.check else "PAIR_REPAIR.md" if a.n >= 500 else "PAIR_REPAIR_trial.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("# PairRepair on the systems of arXiv 2606.21553\n\n" + text, encoding="utf-8")
    print("\n" + text + f"\n-> {out.relative_to(R.ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
