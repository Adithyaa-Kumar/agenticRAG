#!/usr/bin/env python3
"""PairRepair against TitleBridge (arXiv 2612.45681) in larger collections. Evidence only: no reader model, no GPU.
Rules: reports/TITLEBRIDGE_RULES.md, part 2, fixed before the run. TitleBridge is written from its description; its released code has no licence and is not part of this file.
Needs what equal_passages.py and wiki_answers.py left on the disk.
python scripts\\title_bridge.py --part study      second agent study, 91,350 passages, some minutes
python scripts\\title_bridge.py --part wiki       all of Wikipedia, 1,000 questions, resumable (--n 5 for a trial, --rest 1 against heat)"""
from __future__ import annotations

import argparse
import collections
import html
import json
import math
import re
import shutil
import sqlite3
import time
import unicodedata

import numpy as np

import equal_passages as E
import pair_repair as P
import pair_repair_wiki as V
import reproduce_ablation_paper as R
from wiki_answers import append, progress

SEEDS, ADD, WEIGHT, PLACES, POOL, DENSE = 3, 10, 20.0, 2, 100, 0.75       # the paper's fixed settings
STOP = set("""
'd 'll 'm 're 's 've a about above across after afterwards again against all almost alone along already also although always am among amongst amount an and another any anyhow anyone anything anyway
anywhere are around as at back be became because become becomes becoming been before beforehand behind being below beside besides between beyond both bottom but by ca call can cannot could did do does
doing done down due during each eight either eleven else elsewhere empty enough even ever every everyone everything everywhere except few fifteen fifty first five for former formerly forty four from
front full further get give go had has have he hence her here hereafter hereby herein hereupon hers herself him himself his how however hundred i if in indeed into is it its itself just keep last
latter latterly least less made make many may me meanwhile might mine more moreover most mostly move much must my myself n't name namely neither never nevertheless next nine no nobody none noone nor
not nothing now nowhere n‘t n’t of off often on once one only onto or other others otherwise our ours ourselves out over own part per perhaps please put quite rather re really regarding same say see
seem seemed seeming seems serious several she should show side since six sixty so some somehow someone something sometime sometimes somewhere still such take ten than that the their them themselves
then thence there thereafter thereby therefore therein thereupon these they third this those though three through throughout thru thus to together too top toward towards twelve twenty two under unless
until up upon us used using various very via was we well were what whatever when whence whenever where whereafter whereas whereby wherein whereupon wherever whether which while whither who whoever
whole whom whose why will with within without would yet you your yours yourself yourselves ‘d ‘ll ‘m ‘re ‘s ‘ve ’d ’ll ’m ’re ’s ’ve
""".split())                                                               # stop words of spaCy (MIT licence), the list TitleBridge uses
KNOWN = {"plain": 37.1, "own": 45.6, "plain+": 68.2}                       # reports/EQUAL_PASSAGES_evidence.md, size of the full agent
KNOWN_WIKI = {"start": 38.3, "start+": 57.4}                               # reports/WIKI_SCALE.md, part B
ARMS = {"start": "same start", "start+": "PairRepair", "bridge": "TitleBridge", "bridge+": "TitleBridge, then PairRepair"}


def tok(s: str) -> list[str]:
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", html.unescape(s)).casefold())


def content(w) -> set[str]:
    return set(w) - STOP


class Memory:
    """a collection in memory; a page is a title, it may have several passages"""

    def __init__(self, titles: list[str], texts: list[str]):
        self.titles, self.w, self.of, self.by = titles, [tok(x) for x in texts], collections.defaultdict(list), collections.defaultdict(list)
        for i, t in enumerate(titles):
            self.of[t].append(i)
        self.name = {t: tuple(tok(t)) for t in self.of}
        for t, k in self.name.items():
            if k:
                self.by[" ".join(k)].append(t)
        self.long, self.n = max(map(len, self.name.values())), len(self.of)
        self.df = collections.Counter(w for v in self.of.values() for w in content(x for i in v for x in self.w[i]))

    def page(self, i: int):
        return self.titles[i]

    def passages(self, page) -> list[int]:
        return self.of[page]

    def title(self, i: int) -> tuple[str, ...]:
        return self.name[self.titles[i]]

    def words(self, i: int) -> list[str]:
        return self.w[i]

    def named(self, grams: set[str]) -> dict[str, list]:
        return {g: self.by[g] for g in grams if g in self.by}


class Disk:
    """all of Wikipedia; every passage is its own page. The title list and the word counts are built once."""

    def __init__(self, W: V.Wiki, db):
        self.W, self.db, self._w = W, sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True), {}
        m = dict(self.db.execute("select k, v from meta"))
        self.long, self.n, self.df = int(m["long"]), int(m["n"]), collections.Counter(dict(self.db.execute("select word, n from df")))

    def page(self, i: int):
        return i

    def passages(self, page) -> list[int]:
        return [page]

    def title(self, i: int) -> tuple[str, ...]:
        return tuple(tok(self.W.doc(i)[0]))

    def words(self, i: int) -> list[str]:
        if len(self._w) > 5000:
            self._w.clear()
        if i not in self._w:
            self._w[i] = tok(self.W.doc(i)[1])
        return self._w[i]

    def named(self, grams: set[str]) -> dict[str, list]:
        g, out = sorted(grams), collections.defaultdict(list)
        for a in range(0, len(g), 500):
            for k, i in self.db.execute(f"select key, id from titles where key in ({','.join('?' * len(g[a:a + 500]))})", g[a:a + 500]):
                out[k].append(i)
        return out


def build_titles(W: V.Wiki, db, questions: list[str]):
    if shutil.disk_usage(db.parent).free < 2e9 * W.n / V.COUNT:
        raise SystemExit(f"[FAIL] about 2 GB of free disk space is needed on {db.anchor}")
    part = db.with_suffix(".part")
    part.unlink(missing_ok=True)
    c = sqlite3.connect(part)
    c.executescript("pragma journal_mode=off; pragma synchronous=off; create table titles(key text, id integer); create table df(word text primary key, n integer); create table meta(k text primary key, v text);")
    need, df, rows, long, n, t0 = {w for q in questions for w in content(tok(q))}, collections.Counter(), [], 0, 0, time.perf_counter()
    for i, t, x in W.db.execute("select id, title, text from docs"):
        k = tok(t)
        long, n = max(long, len(k)), n + 1
        if k:
            rows.append((" ".join(k), i))
        df.update(need.intersection(tok(x)))
        if len(rows) >= 50_000:
            c.executemany("insert into titles values(?,?)", rows)
            rows = []
        if n % 1_000_000 == 0:
            print(f"  read {n:,} passages, {(time.perf_counter() - t0) / 60:.0f} min", flush=True)
    c.executemany("insert into titles values(?,?)", rows)
    c.execute("create index by_key on titles(key, id)")
    c.executemany("insert into df values(?,?)", df.items())
    c.executemany("insert into meta values(?,?)", [("long", str(long)), ("n", str(n))])
    c.commit()
    c.close()
    part.replace(db)
    print(f"  title list ready, {(time.perf_counter() - t0) / 60:.0f} min", flush=True)


def order(M, pool: list[int], score) -> list[int]:
    """the start: the pool by score, one passage per page"""
    s, best = score(pool), {}
    for i in sorted(pool, key=lambda i: -s[i]):
        best.setdefault(M.page(i), i)
    return list(best.values())


def bridge(M, question: str, ranked: list[int], score, k: int) -> list[int]:
    """TitleBridge: ranked = the start in full length, score = passages -> {passage: score}; returns k passages"""
    q = set(tok(question))
    known = content(q)
    open_name = lambda t: bool(content(t) - q)                             # a title counts only if it says something the question does not
    seeds, have, found = ranked[:SEEDS], {M.page(i) for i in ranked}, {}
    for r, i in enumerate(seeds):                                          # 1 pages outside the pool that a seed names
        w = M.words(i)
        for g, pages in M.named({" ".join(w[a:b]) for a in range(len(w)) for b in range(a + 1, min(a + M.long, len(w)) + 1)}).items():
            if open_name(g.split()):
                for p in pages:
                    if p not in have:
                        found.setdefault(p, r)
    s = score([*ranked, *(i for p in found for i in M.passages(p))])
    rep = {p: min(M.passages(p), key=lambda i: (-s[i], i)) for p in found}
    new = [rep[p] for p in sorted(found, key=lambda p: (found[p], -s[rep[p]], rep[p]))[:ADD]]
    D = seeds + [i for *_, i in sorted([(-s[i], 0, n, i) for n, i in enumerate(ranked[SEEDS:])] + [(-s[i], 1, i, i) for i in new])]
    text, name = [f" {' '.join(M.words(i))} " for i in D], [M.title(i) for i in D]
    ok, key, link = [open_name(t) for t in name], [f" {' '.join(t)} " for t in name], {}
    for r in range(len(seeds), len(D)):                                    # 2 title links in either direction, best seed first
        h = next((h for h in range(len(seeds)) if (ok[r] and key[r] in text[h]) or (ok[h] and key[h] in text[r])), None)
        if h is not None:
            link[r] = h
    o = [*range(len(seeds)), *sorted(range(len(seeds), len(D)), key=lambda r: r + 1 - (WEIGHT / math.sqrt(link[r] + 1) if r in link else 0))]
    idf = lambda w: math.log((M.n + 1) / (M.df[w] + 1)) / math.log(M.n + 1)

    def rest(r: int) -> float:
        need = sorted(known - set(M.words(D[link[r]])))                    # 3 question words the seed does not have
        total = sum(map(idf, need))
        return sum(idf(w) for w in need if w in set(M.words(D[r]))) / total if total else 0.0

    up = sorted((r for r in o[k:] if r in link), key=lambda r: (link[r], -rest(r), r))[:min(PLACES, k)]
    return [D[r] for r in [*o[:min(k, len(o)) - len(up)], *up]]


def table(rows: dict[str, dict], extra: dict) -> list[str]:
    s, b = lambda v: f"{100 * np.mean(v):.1f}", lambda d: P.fmt(R.boot(d))
    head = [*extra, *ARMS.values()]
    return ["| setting | " + " | ".join(head) + " | PairRepair minus TitleBridge | PairRepair after TitleBridge, gain |", "|---|" + "---|" * (len(head) + 2),
            *(f"| {n} | " + " | ".join(s(z[k]) if k in z else "" for k in [*extra.values(), *ARMS]) + f" | {b(z['start+'] - z['bridge'])} | {b(z['bridge+'] - z['bridge'])} |" for n, z in rows.items())]


def study(n: int) -> list[str]:
    log = E.logs()
    count, art, gold = E.questions()
    pieces = [(f"{t}_{k}", t, x) for t, text in art.items() for k, x in enumerate(E.cut(text))]
    if (count, len(art), len(pieces)) != E.SIZE:
        raise SystemExit("[FAIL] NOT VALID: this is not the collection of that study. Send me this output.")
    if not (E.DATA / "all-minilm.npz").exists():
        raise SystemExit("[FAIL] all-minilm.npz is missing; run python scripts\\equal_passages.py --check first")
    at = {k: i for i, (k, _, _) in enumerate(pieces)}
    z = np.load(E.DATA / "all-minilm.npz")
    docs, qs = z["docs"], dict(zip(z["ids"].tolist(), z["qs"]))
    print("building the link index and the title list, some minutes ...", flush=True)
    C = P.Corpus([(t, x) for _, t, x in pieces])
    M = Memory(C.title, C.text)
    ids, out, moved, t0 = sorted(log["baseline_a"])[: n or None], collections.defaultdict(lambda: collections.defaultdict(list)), collections.Counter(), time.perf_counter()
    for m, q in enumerate(ids, 1):
        text, own, five = log["baseline_a"][q]["question"], E.held(log["main_system"][q], at), E.held(log["baseline_a"][q], at)
        cos, bm = docs @ qs[q], C.bm25(text)
        near = np.argsort(-cos, kind="stable")
        pool, long = near[:POOL], [*five, *(i for i in near[:40].tolist() if i not in five)]
        unit = lambda v: (v.astype(float) - v[pool].min()) / (float(v[pool].max() - v[pool].min()) or 1.0)
        mix = DENSE * unit(cos) + (1 - DENSE) * unit(bm)
        score = lambda x: {i: mix[i] for i in x}
        ranked = order(M, pool.tolist(), score)
        for name, k in (("size of the full agent", len(own)), ("5 passages", 5)):
            S = {"plain": long[:k], "start": ranked[:k], "bridge": bridge(M, text, ranked, score, k)}
            S |= {"own": own} if k == len(own) and name[0] == "s" else {}
            S |= {a + "+": E.repair(C, text, S[a]) for a in ("plain", "start", "bridge")}
            if len({len(x) for x in S.values()}) != 1:
                raise SystemExit("[FAIL] the arms do not have the same size")
            for a, x in S.items():
                out[name][a].append(float(gold[q] <= {C.title[i] for i in x}))
            for a in ("start+", "bridge"):
                moved[name, a] += len(set(S[a]) - set(S["start"]))
        progress(m, len(ids), t0, "question")
    rows = {k: {a: np.array(v) for a, v in x.items()} for k, x in out.items()}
    big, small = rows["size of the full agent"], rows["5 passages"]
    bad = [] if n else [a for a, v in KNOWN.items() if abs(100 * big[a].mean() - v) > 0.0501]
    word = lambda d: "TRIAL SIZE, NOT A RESULT" if n else "NOT VALID (guard)" if bad else E.side(R.boot(d))
    d = {"B1. PAIRREPAIR MINUS TITLEBRIDGE, size of the full agent": big["start+"] - big["bridge"], "B2. PAIRREPAIR MINUS TITLEBRIDGE, 5 passages": small["start+"] - small["bridge"], "B4. TITLEBRIDGE MINUS THE FULL AGENT": big["bridge"] - big["own"]}
    return [f"## Second agent study, {len(ids)} questions, {len(pieces)} passages of 100 words", "", *table(rows, {"plain RAG": "plain", "plain RAG + PairRepair": "plain+", "full agent": "own"}), "",
            *(f"**{k}: {word(v)}**   {P.fmt(R.boot(v))}" for k, v in d.items()),
            f"guard, values of the earlier report: {'not checked in a trial' if n else 'DIFFERENT for ' + ', '.join(bad) if bad else 'ok'}",
            "passages changed per question, PairRepair / TitleBridge: " + "; ".join(f"{k} {moved[k, 'start+'] / len(ids):.2f} / {moved[k, 'bridge'] / len(ids):.2f}" for k in rows)]


def wiki(n: int, rest: float) -> list[str]:
    if not (V.DATA / "wiki.sqlite").exists():
        raise SystemExit("[FAIL] the Wikipedia index is missing. Run: python scripts\\pair_repair_wiki.py --n 20")
    V.quiet()
    W = V.Wiki(V.DATA / "wiki.sqlite")
    small, gold = P.corpus()
    data = {e: R.load(s) for e, s in R.EVIDENCE.items()}
    held = [q for q in R.held_out(data["agent"])["held out"] if all(data[e][q]["prompt"] for e in data)]
    phase3 = {q for s in R.plan(500)[0] for q in s}
    every = [q for q in held if q not in phase3][:1000]
    questions, ids = {q: R.parse_plain(data["plain"][q]["prompt"])[1] for q in every}, every[: n or None]
    db = V.DATA / "titles.sqlite"
    if not db.exists():
        print("building the title list, once ...", flush=True)
        build_titles(W, db, [questions[q] for q in every])
    M = Disk(W, db)
    before = P.read_log(R.TABLES / "wiki_sets.jsonl", lambda x: (x["start"], x["qid"]))
    log = R.TABLES / "title_bridge_wiki.jsonl"
    done = P.read_log(log, lambda x: x["qid"])
    left, t0 = [q for q in ids if q not in done], time.perf_counter()
    print(f"{len(ids)} questions, {len(left)} to do", flush=True)
    for m, q in enumerate(left, 1):
        text = questions[q]
        match = " OR ".join(f'"{x}"' for x in dict.fromkeys(x for x in P.words(text) if x not in P.STOP))     # the search of pair_repair_wiki.py
        points = {i: -r for i, r in W.db.execute("select rowid, rank from fts where fts match ? order by rank limit ?", (match, POOL))}
        ranked = list(points)

        def score(x):
            miss = [i for i in dict.fromkeys(x) if i not in points]
            if miss:
                points.update({i: -r for i, r in W.db.execute(f"select f.rowid, f.rank from fts f where fts match ? and +f.rowid in ({','.join(map(str, miss))})", (match,))})
            return {i: points.get(i, 0.0) for i in x}                      # no question word at all: 0

        S, B = ranked[:V.K], bridge(M, text, ranked, score, V.K)
        done[q] = {"qid": q, "start": S, "start+": V.repair(W, text, S)[0], "bridge": B, "bridge+": V.repair(W, text, B)[0]}
        append(log, done[q], m == 1)
        progress(m, len(left), t0, "question")
        time.sleep(rest)
    G = {q: {V.same(t) for t in gold[q]} for q in ids}
    z = {a: np.array([float(G[q] <= {W.doc(i)[0] for i in done[q][a]}) for q in ids]) for a in ARMS}
    old = [q for q in ids if ("wiki", q) in before]
    alike = 100 * np.mean([before["wiki", q]["S"] == done[q]["start"] for q in old]) if old else 0.0
    bad = [] if n else [a for a, v in KNOWN_WIKI.items() if abs(100 * z[a].mean() - v) > 0.0501]
    ok = alike >= 99 and not bad
    v = R.boot(z["start+"] - z["bridge"])
    move = lambda a: np.mean([len(set(done[q][a]) - set(done[q]["start"])) for q in ids])
    return [f"## All of Wikipedia, {len(ids)} questions, {W.n:,} passages, BM25 start, 10 passages", "", *table({"all of Wikipedia": z}, {}), "",
            f"**B3. PAIRREPAIR MINUS TITLEBRIDGE: {'TRIAL SIZE, NOT A RESULT' if n else E.side(v) if ok else 'NOT VALID (guard)'}**   {P.fmt(v)}",
            f"guard, same start as in the earlier run: {alike:.1f}% of {len(old)} questions; values of the earlier report: {'not checked in a trial' if n else 'DIFFERENT for ' + ', '.join(bad) if bad else 'ok'}",
            f"passages changed per question, PairRepair / TitleBridge: {move('start+'):.2f} / {move('bridge'):.2f}"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=("study", "wiki"), required=True)
    ap.add_argument("--n", type=int, default=0, help="first n questions, for a trial")
    ap.add_argument("--rest", type=float, default=0, help="seconds of rest after every question (wiki), against heat")
    a = ap.parse_args()
    R.TABLES.mkdir(parents=True, exist_ok=True)
    L = ["# PairRepair against TitleBridge, evidence only", "", "Share of questions with all gold articles, percent. Same start and same number of passages in every row. Both methods frozen.", "",
         *(study(a.n) if a.part == "study" else wiki(a.n, a.rest)), "", "Rules: reports/TITLEBRIDGE_RULES.md, part 2"]
    f = R.REPORTS / f"TITLEBRIDGE_{a.part}{'_trial' if a.n else ''}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n" + "\n".join(L) + f"\n\n-> reports/{f.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
