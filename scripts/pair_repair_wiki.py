#!/usr/bin/env python3
"""PairRepair when it must choose among all 5,233,329 Wikipedia introductions. Evidence only: no LLM, no GPU.
Part A: start from the evidence the paper's two systems used.   Part B: start from BM25 over all of Wikipedia.
Rules in reports/WIKI_SCALE_RULES.md, fixed before the run. The index lives on disk (SQLite), so memory use stays small.
python scripts\\pair_repair_wiki.py --download     only fetch the 643 MB file
python scripts\\pair_repair_wiki.py                fetch, build the index once, run (resumable; --n 20 for a trial)"""
from __future__ import annotations

import argparse
import collections
import ctypes
import gzip
import html
import json
import math
import re
import shutil
import sqlite3
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from functools import lru_cache

import numpy as np

import pair_repair as P
import reproduce_ablation_paper as R

DATA = R.ROOT / "data" / "raw" / "hotpot_wiki"
URLS = ["https://huggingface.co/datasets/BeIR/hotpotqa/resolve/" + c + "/corpus.jsonl.gz" for c in ("36f42348b7af61db78f83ab13d5e7be05122617a", "main")]
COUNT, FREE_GB, BAR, K = 5_233_329, 15, 6.5, 10
ARMS = ("gap", "bm25")
START = {"plain": "A. paper's plain RAG", "agent": "A. paper's best agent", "wiki": "B. BM25 over all of Wikipedia"}


def same(t: str) -> str:
    """one spelling per title"""
    return unicodedata.normalize("NFC", html.unescape(t)).strip()


def name_key(title: str) -> str | None:
    """the words under which other passages name this title; the rule of pair_repair.Corpus"""
    k = P.words(re.sub(r"\s*\([^)]*\)$", "", title))
    return " ".join(k) if len(k) > 1 or (k and len(k[0]) > 4) else None


def download():
    p = DATA / "corpus.jsonl.gz"
    if p.exists():
        return p
    DATA.mkdir(parents=True, exist_ok=True)
    part, err = p.with_suffix(".part"), None
    for url in URLS:
        for _ in range(5):
            have = part.stat().st_size if part.exists() else 0
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {}), timeout=60) as r:
                    have = have if r.status == 206 else 0
                    size, shown = have + int(r.headers.get("Content-Length") or 0), -1
                    with part.open("ab" if have else "wb") as f:
                        while b := r.read(1 << 20):
                            f.write(b)
                            have += len(b)
                            if have // (50 << 20) != shown:
                                shown = have // (50 << 20)
                                print(f"  downloaded {have >> 20} of {size >> 20} MB", flush=True)
                if have < size:
                    raise OSError("connection closed early")
                part.replace(p)
                return p
            except urllib.error.HTTPError as e:
                if e.code == 416:                                        # the partial file is already complete
                    part.replace(p)
                    return p
                err = e
                if e.code == 404:
                    break
            except OSError as e:
                err = e
            time.sleep(3)
    raise SystemExit(f"[FAIL] download stopped: {err!r}\nRun the same command again; it goes on where it stopped.")


def build(src, db, questions: list[str], count: int):
    """docs = the passages; fts = word index (Porter stems) over them; df = document counts of the question words, with the stems PairRepair uses"""
    if shutil.disk_usage(db.parent).free < FREE_GB * 1e9 * count / COUNT:
        raise SystemExit(f"[FAIL] about {FREE_GB} GB of free disk space is needed on {db.anchor}")
    part = db.with_suffix(".part")
    part.unlink(missing_ok=True)
    c = sqlite3.connect(part)
    c.executescript("pragma journal_mode=off; pragma synchronous=off; pragma cache_size=-200000; pragma temp_store=file;"
                    "create table docs(id integer primary key, title text, text text, key text); create table df(stem text primary key, n integer); create table meta(k text primary key, v text);")
    st = P.Corpus.__new__(P.Corpus)
    import snowballstemmer
    st._stem, st._sw = {}, snowballstemmer.stemmer("english")
    need = {s for q in questions for s in st.stems(q)}
    df, rel, rows, n, t0 = collections.Counter(), {}, [], 0, time.perf_counter()
    with gzip.open(src, "rt", encoding="utf-8") as f:
        for line in f:
            x = json.loads(line)
            t, s = same(x["title"]), html.unescape(x["text"])
            hit = set()
            for w in set(P.words(t + " " + s)):
                if w not in rel:
                    y = None if w in P.STOP else st._sw.stemWord(w)
                    rel[w] = y if y in need else None
                if rel[w]:
                    hit.add(rel[w])
            df.update(hit)
            rows.append((n, t, s, name_key(t)))
            n += 1
            if len(rel) > 1_000_000:
                rel.clear()
            if len(rows) == 20_000:
                c.executemany("insert into docs values(?,?,?,?)", rows)
                rows = []
            if n % 500_000 == 0:
                print(f"  read {n:,} passages, {(time.perf_counter() - t0) / 60:.0f} min", flush=True)
    c.executemany("insert into docs values(?,?,?,?)", rows)
    if n != count:
        raise SystemExit(f"[FAIL] {n:,} passages in the file, {count:,} expected; delete {src} and run again")
    c.executemany("insert into df values(?,?)", df.items())
    print("  indexing titles ...", flush=True)
    c.execute("create index by_key on docs(key)")
    c.execute("create index by_title on docs(title)")
    print("  indexing words (the longest step) ...", flush=True)
    c.execute("create virtual table fts using fts5(title, text, content='docs', content_rowid='id', tokenize='porter unicode61 remove_diacritics 0')")
    c.execute("insert into fts(fts, rank) values('hashsize', 67108864)")
    c.execute("insert into fts(fts) values('rebuild')")
    c.executemany("insert into meta values(?,?)", [("n", str(n)), ("sha256", R.sha(src))])
    c.commit()
    c.close()
    part.replace(db)
    print(f"  index ready, {(time.perf_counter() - t0) / 60:.0f} min, {db.stat().st_size / 1e9:.1f} GB", flush=True)


class Wiki:
    """The parts of pair_repair.Corpus that the method needs, read from disk. Passages of a system that are not in the snapshot get negative ids."""
    stems, idf = P.Corpus.stems, P.Corpus.idf

    def __init__(self, db):
        import snowballstemmer
        self.db = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
        self.db.execute("pragma cache_size=-300000")
        self._stem, self._sw = {}, snowballstemmer.stemmer("english")
        self.meta = dict(self.db.execute("select k, v from meta"))
        self.n, self.df, self.extra = int(self.meta["n"]), collections.Counter(dict(self.db.execute("select stem, n from df"))), {}
        self.doc, self.set = lru_cache(200_000)(self._doc), lru_cache(200_000)(self._set)
        self.out, self.inn = lru_cache(50_000)(self._out), lru_cache(50_000)(self._inn)
        self.search = lru_cache(16)(self._search)                        # the slowest step; one search serves all starts of a question

    def _doc(self, i: int) -> tuple[str, str]:
        return self.extra[i] if i < 0 else self.db.execute("select title, text from docs where id=?", (i,)).fetchone()

    def _set(self, i: int) -> set[str]:
        s = set(self.stems(" ".join(self.doc(i))))
        if len(self._stem) > 1_000_000:
            self._stem.clear()
        return s

    def find(self, title: str) -> int | None:
        r = self.db.execute("select min(id) from docs where title=?", (same(title),)).fetchone()
        return r[0]

    def hold(self, title: str, text: str) -> int:
        """id of a passage that a system retrieved"""
        i = self.find(title)
        if i is None:
            i = next((k for k, v in self.extra.items() if v == (same(title), text)), -len(self.extra) - 1)
            self.extra[i] = (same(title), text)
        return i

    def _out(self, i: int) -> frozenset[int]:
        """passages whose title is named in passage i"""
        w = P.words(self.doc(i)[1])
        g = list({" ".join(w[a:b]) for a in range(len(w)) for b in range(a + 1, min(a + 12, len(w)) + 1)})
        o = set()
        for k in range(0, len(g), 500):
            o.update(r[0] for r in self.db.execute(f"select id from docs where key in ({','.join('?' * len(g[k:k + 500]))})", g[k:k + 500]))
        return frozenset(o - {i})

    def _inn(self, i: int) -> frozenset[int]:
        """passages that name the title of passage i; stops at HUB + 1, because more than HUB are not followed"""
        k, o = name_key(self.doc(i)[0]), set()
        if k and len(k.split()) <= 12:
            for j, s in self.db.execute("select f.rowid, d.text from fts f join docs d on d.id = f.rowid where fts match ?", (f'text : "{k}"',)):
                if j != i and f" {k} " in f" {' '.join(P.words(s))} ":   # the index matches stems, the rule wants the exact words
                    o.add(j)
                    if len(o) > P.HUB:
                        break
        return frozenset(o)

    def _search(self, q: str, k: int = 30) -> list[int]:
        """BM25 over all passages, best k"""
        w = list(dict.fromkeys(x for x in P.words(q) if x not in P.STOP))
        return [r[0] for r in self.db.execute("select rowid from fts where fts match ? order by rank limit ?", (" OR ".join(f'"{x}"' for x in w), k))] if w else []


def choices(C, question: str, S: list[int]) -> tuple[dict, list[int]]:
    """pair_repair.pick() for the arms gap, rule (no gap check) and alone (linked passage scored by itself), without the features that only the trained ranker needs.
    -> (arm -> (passage, partner) or None, linked passages it could choose from)"""
    out, inn, sets = ((C.out.__getitem__, C.inn.__getitem__, C.set.__getitem__) if isinstance(C.set, list) else (C.out, C.inn, C.set))
    w = {x: C.idf(x) for x in set(C.stems(question))}
    tot, hit = sum(w.values()) or 1.0, {}

    def cov(*ids):
        for i in ids:
            if i not in hit:
                hit[i] = w.keys() & sets(i)
        return sum(w[x] for x in sorted(set().union(*(hit[i] for i in ids)))) / tot

    links, own = collections.defaultdict(list), set(S)
    for i in dict.fromkeys(S):
        for j in out(i) | (inn(i) if len(inn(i)) <= P.HUB else set()):
            if j not in own:
                links[j].append(i)
    held = max((cov(i, j) for i in S for j in S if i < j and (j in out(i) or i in out(j))), default=0.0)
    best = single = None
    for j in sorted(links):
        pair = [cov(i, j) for i in links[j]]
        partner = links[j][int(np.argmax(pair))]
        if best is None or max(pair) > best[0]:
            best = max(pair), j, partner
        if single is None or cov(j) > single[0]:
            single = cov(j), j, partner
    return {"gap": best[1:] if best and best[0] > held else None, "rule": best and best[1:], "alone": single and single[1:]}, list(links)


def repair(C, question: str, S: list[int]) -> tuple[list[int], list[int]]:
    """PairRepair, main version -> (new evidence, linked passages it could choose from)"""
    c, links = choices(C, question, S)
    return (P.change(S, *c["gap"])[0] if c["gap"] else S), links


def quiet():
    """lower priority, so that the laptop stays usable"""
    try:
        if sys.platform == "win32":
            k = ctypes.windll.kernel32
            k.GetCurrentProcess.restype = ctypes.c_void_p
            k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x4000)
    except (AttributeError, OSError):
        pass


def verdict(gain: tuple, over: tuple) -> str:
    return "PASS" if gain[0] >= BAR and gain[1] > 0 and over[1] > 0 else "FAIL"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true", help="only fetch the file")
    ap.add_argument("--n", type=int, default=0, help="first n questions of each part, for a trial")
    ap.add_argument("--count", type=int, default=COUNT, help=argparse.SUPPRESS)   # for the plumbing test only
    a = ap.parse_args()
    quiet()
    db = DATA / "wiki.sqlite"
    if a.download or not db.exists():
        print("Wikipedia introductions (HotpotQA snapshot, 643 MB) ...", flush=True)
        src = download()
        if a.download:
            print(f"ready: {src}")
            return 0
    data = {e: R.load(s) for e, s in R.EVIDENCE.items()}
    questions = {q: R.parse_plain(x["prompt"])[1] for q, x in data["plain"].items() if x["prompt"]}
    if not db.exists():
        print("building the index, once ...", flush=True)
        build(src, db, sorted(questions.values()), a.count)
    W = Wiki(db)
    small, gold = P.corpus()
    held = [q for q in R.held_out(data["agent"])["held out"] if all(data[e][q]["prompt"] for e in data)]
    phase3 = {q for s in R.plan(500)[0] for q in s}
    own = set([q for q in held if q not in phase3][: a.n or 1000])
    todo = [(e, q) for k, q in enumerate(held) for e in START if (q in own if e == "wiki" else not a.n or k < a.n)]
    log = R.TABLES / f"wiki_scale{'' if a.count == COUNT else '_test'}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    done = P.read_log(log, lambda x: (x["start"], x["qid"]))
    left = [k for k in todo if k not in done]
    print(f"{len(todo)} cases, {len(left)} to do", flush=True)
    title = lambda i: W.doc(i)[0]
    G = {q: {same(t) for t in gold[q]} for q in held}
    t0 = time.perf_counter()
    with log.open("a", encoding="utf-8") as f:
        f.write("\n" if f.tell() and left else "")                       # a line cut off by a crash stays alone
        for n, (e, q) in enumerate(left, 1):
            x = {"start": e, "qid": q}
            if e == "wiki":
                r = W.search(questions[q])
                S, nxt = r[:K], r[K:K + 1]
            else:
                ps, ids = P.evidence(small, R.EVIDENCE[e], data[e][q]["prompt"])
                S = [W.hold(small.title[i], small.text[i]) for i in ids]
                nxt = next(([j] for j in W.search(questions[q]) if j not in S), [])
                T, cand = repair(small, questions[q], ids)
                x["small"] = {"full": P.full(small, gold[q], T), "links": len(cand)}
            T, cand = repair(W, questions[q], S)
            N = P.change(S, nxt[0])[0] if nxt else S
            have = {title(i) for i in S}
            x |= {"before": float(G[q] <= have), "gap": float(G[q] <= {title(i) for i in T}), "bm25": float(G[q] <= {title(i) for i in N}), "changed": T != S, "links": len(cand),
                  "reach": float(G[q] <= have | {title(i) for i in cand}), "gold_there": all(W.find(t) is not None for t in G[q]), "outside": sum(i < 0 for i in S), "added": title(T[-1]) if T != S else None}
            done[e, q] = x
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
            f.flush()
            if n in (10, 100) or n % 500 == 0 or n == len(left):
                el = time.perf_counter() - t0
                print(f"  {n}/{len(left)}  {el / n:.2f} s per case  about {el / n * (len(left) - n) / 3600:.1f} h left", flush=True)

    small_n = "TRIAL SIZE, NOT A RESULT: " if a.n else ""
    L = [f"# PairRepair among {W.n:,} Wikipedia introductions, evidence only", "", "Share of questions with all gold evidence. Method frozen, no LLM.", "",
         "| start | questions | before | next BM25 passage (control) | PairRepair, small corpus | PairRepair, all of Wikipedia | gain | minus control | questions changed |", "|---|---|---|---|---|---|---|---|---|"]
    V, D = [], ["", "| start | linked passages to choose from, median: small corpus / Wikipedia | all gold held or one link away | broke a complete set | gold article in the snapshot |", "|---|---|---|---|---|"]
    for e, name in START.items():
        r = [done[k] for k in todo if k[0] == e]
        z = {k: np.array([x[k] for x in r], float) for k in ("before", "gap", "bm25", "changed", "links", "reach", "gold_there")}
        gain, over = R.boot(z["gap"] - z["before"]), R.boot(z["gap"] - z["bm25"])
        m = lambda v: f"{100 * np.mean(v):.1f}"
        sm = [x["small"] for x in r if "small" in x]
        few = f"{np.median([x['links'] for x in sm]):.0f}" if sm else "-"
        L.append(f"| {name} | {len(r)} | {m(z['before'])} | {m(z['bm25'])} | {m([x['full'] for x in sm]) if sm else '-'} | {m(z['gap'])} | {P.fmt(gain)} | {P.fmt(over)} | {100 * z['changed'].mean():.0f}% |")
        D.append(f"| {name} | {few} / {np.median(z['links']):.0f} | {m(z['reach'])} | {m((z['before'] == 1) & (z['gap'] == 0))} | {m(z['gold_there'])} |")
        V.append(f"**{name}: {small_n}{verdict(gain, over)}**   gain {P.fmt(gain)} (needs at least +{BAR}, interval above 0), minus the control {P.fmt(over)} (needs the interval above 0)")
    there = np.mean([done[k]["gold_there"] for k in todo])
    L += ["", *V, *D, "", *(["**WARNING: more than 3% of the gold articles were not found under their title. Check the titles before reading the result.**", ""] if there < 0.97 else []),
          f"file sha256 {W.meta['sha256']}; evidence passages of the paper that are not in the snapshot: {sum(x['outside'] for x in done.values())}", "Rules: reports/WIKI_SCALE_RULES.md. Better evidence is not yet a better answer: answers are a separate test."]
    text = "\n".join(L) + "\n"
    out = R.REPORTS / f"WIKI_SCALE{'_trial' if a.n else ''}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print("\n" + text + f"\n-> reports/{out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
