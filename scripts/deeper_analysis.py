#!/usr/bin/env python3
"""More views of the finished tests, for the paper: further measures, question types, evidence states, remaining errors, link reach, search ranks, cost.
Saved answers and files only: no model, no new answers, nothing tuned. All of it was looked at after the verdicts were known, so it is descriptive.
python scripts\\deeper_analysis.py        about 8 minutes -> reports/DEEPER_ANALYSIS.md and results/tables/deeper_analysis.json"""
from __future__ import annotations

import collections
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

import answer_order as A
import equal_passages as E
import pair_repair as P
import pair_repair_wide as W
import reproduce_ablation_paper as R
import title_anchor_agents as TA
import title_anchor_compare as T

QWEN, LLAMA = "qwen", "llama"
rows: list[dict] = []


class Stop(Exception):
    pass


# ---- every saved answer as one row, found again by the script that made it ----
def add(test, arm, reader, qid, gold, ans, full, kind, rec, **more):
    rows.append({"test": test, "arm": arm, "reader": reader, "qid": qid, "gold": gold, "ans": ans, "full": float(full), "type": kind, "ptok": rec.get("ptok"), "sec": rec.get("sec"), **more})


def main_locals(mod, argv: list[str]) -> dict:
    """run a script from its saved answers and take the variables of its main() when it is about to write the report; nothing is written"""
    got, orig = {}, Path.write_text

    def stop(self, *a, **k):
        f = sys._getframe(1)
        while f:
            if f.f_code.co_name == "main" and f.f_code.co_filename.endswith(mod.__name__ + ".py"):
                got.update(f.f_locals)
            f = f.f_back
        raise Stop
    Path.write_text, sys.argv = stop, [mod.__name__, "--saved", *argv]
    try:
        mod.main()
    except Stop:
        return got
    finally:
        Path.write_text = orig
    raise SystemExit(f"[FAIL] {mod.__name__} did not reach its report")


def report_args(mod, argv: list[str], names: tuple[str, ...]) -> dict:
    got, orig = {}, mod.report

    def stop(*a):
        got.update(zip(names, a))
        raise Stop
    mod.report, sys.argv = stop, [mod.__name__, "--saved", *argv]
    try:
        mod.main()
    except Stop:
        return got
    finally:
        mod.report = orig
    raise SystemExit(f"[FAIL] {mod.__name__} did not reach its report")


def lines(name: str) -> list[dict]:
    return [json.loads(x) for x in (R.TABLES / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def collect():
    import duckdb
    kind = {a: (b, c) for a, b, c in duckdb.sql(f"select question_id, type, level from read_parquet('{P.fetch('subsets/train_subset').as_posix()}')").fetchall()}
    kind2 = dict(duckdb.sql(f"select id, type from read_parquet('{(E.DATA / 'validation.parquet').as_posix()}')").fetchall())
    log = P.read_log(R.TABLES / "swap_2606_21553_qwen2.5_7b.jsonl", lambda x: (x["evidence"], x["prompt"], x["qid"]))
    samples, _, data = R.plan(500)
    g = report_args(P, [], ("C", "gold", "samples", "data", "base", "B", "done", "model"))
    full = lambda S, q: g["gold"][q] <= {g["C"].title[i] for i in S}
    for k, s in enumerate(samples):
        for q in s:
            ref = [data["agent"][q]["gold"]]
            for e in R.EVIDENCE:
                for p in ("plain", "agent"):
                    add("swap", f"{e}|{p}", QWEN, q, ref, R.parse_answer(p, log[e, p, q]["response"]), full(g["B"]["original", e, q]["S"], q), kind[q][0], log[e, p, q], sample=k, level=kind[q][1])
                b = g["B"]["gap", e, q]
                r = g["done"][P.key(b["prompt"])] if b["prompt"] else log[e, "agent", q]
                add("swap", f"{e}+PR|agent", QWEN, q, ref, R.parse_answer("agent", r["response"]), full(b["S"], q), kind[q][0], r, sample=k, level=kind[q][1])
    for rd, argv in ((QWEN, []), (LLAMA, ["--short", "--model", "llama3.1:8b"])):
        g = report_args(W, argv, ("D", "B", "done"))
        for name, (_, Q, _, _) in g["D"].items():
            X = {x["id"]: x for x in Q}
            for (n, arm, i), b in g["B"].items():
                if n == name:
                    r = g["done"][b["key"]]
                    add(name, arm, rd, i, X[i]["answers"], R.parse_answer("agent", r["response"]), X[i]["gold"] <= set(b["S"]), X[i]["type"], r)
    for part, rd, argv in (("2wiki", QWEN, []), ("2wiki", LLAMA, ["--short", "--model", "llama3.1:8b"]), ("hotpot", QWEN, []), ("hotpot", LLAMA, ["--answer-first", "--model", "llama3.1:8b"])):
        L = main_locals(A, ["--part", part, *argv])
        for c in L["order"]:
            for q, y in zip(L["ids"], L["ans"][c]):
                b = L["B"][(*c, q)]
                add("order_" + part, "|".join(c), rd, q, L["X"][q]["answers"], y, b["full"], kind[q][0] if part == "hotpot" else L["X"][q]["type"], L["done"][L["key"](c[1], b["p"])])
    for s in ("main_system", "baseline_b"):
        L = main_locals(E, ["--system", s])
        for q in L["keep"]:
            for k in E.ARMS:
                r, S = L["done"][P.key(L["ask_for"][q, k])], L["E"][s, q][k]
                add(s, k, QWEN, q, [L["log"][s][q]["gold_answer"]], r["response"].strip(), L["gold"][q] <= {L["C"].title[i] for i in S}, kind2[q], r)
    L = main_locals(TA, [])
    for q in L["keep"]:
        for k in ("walk", "walk+"):
            r, S = L["done"][P.key(L["p"][q, k])], L["S"][L["y"], q][k]
            add("main_system", k, QWEN, q, [L["log"][L["y"]][q]["gold_answer"]], r["response"].strip(), L["gold"][q] <= {L["titles"][i] for i in S}, kind2[q], r)
    L = main_locals(T, ["--data", "2wikimultihopqa"])
    for i, v in L["B"].items():
        x = L["Q"][i]
        for k in T.ARMS:
            r = L["done"][P.key(v[k])]
            add("anchors_2wiki", k, QWEN, x["id"], x["answers"], R.parse_answer("agent", r["response"]), x["gold"] <= set(L["E"][k][i]), x["type"], r)
    # Wikipedia: of the two new answers of a case the first belongs to the original evidence; answers that existed already are taken from the earlier tests
    scale, sets = ({(x["start"], x["qid"]): x for x in lines(f)} for f in ("wiki_scale.jsonl", "wiki_sets.jsonl"))
    old = {(x["test"], x["arm"], x["qid"]): x for x in rows if x["test"] in ("swap", "order_hotpot") and x["reader"] == QWEN}
    for f, rd in (("wiki_answers_qwen2.5_7b.jsonl", QWEN), ("wiki_answers_llama3.1_8b.jsonl", LLAMA)):
        new = collections.defaultdict(list)
        for x in lines(f):
            new[x["start"], x["qid"]].append({**x, "ans": R.parse_answer("agent", x["response"])})
        for (e, q), z in sets.items():
            if rd == LLAMA and e != "wiki":
                continue
            v, moved = new.get((e, q), []), bool(z["arms"]["gap"])
            if e == "wiki":
                a = v[0]
                b = v[1] if moved and len(v) > 1 else a
            else:
                a = old.get(("swap", f"{e}|agent", q)) or old.get(("order_hotpot", f"{e}|paper", q))
                if a is None:
                    continue                                             # 2 of 2,500: no saved answer to the original evidence under this name
                b = a if not moved else v[0] if v else old.get(("swap", f"{e}+PR|agent", q)) or old.get(("order_hotpot", "repaired|paper", q)) or a
            for arm, r, k in (("before", a, "before"), ("after", b, "gap")):
                add("wiki_" + e, arm, rd, q, [data["agent"][q]["gold"]], r["ans"], scale[e, q][k], kind[q][0], r)


# ---- measures ----
def measures(ans: str, gold: list[str]) -> tuple:
    def one(g):
        a, b = R.norm(ans), R.norm(g)
        f = R.f1(ans, g)
        x, y = a.split(), b.split()
        n = sum((collections.Counter(x) & collections.Counter(y)).values()) if f else 0
        return f, n / len(x) if x else 0.0, n / len(y) if y else 0.0
    return max(R.em(ans, g) for g in gold), *max(map(one, gold)), max(R.contains(ans, g) for g in gold), len(ans.split())


def piv(d, test, col="em", reader=QWEN):
    x = d[(d.test == test) & (d.reader == reader)]
    return x.pivot_table(index="qid", columns="arm", values=col, aggfunc="first").reindex(x.qid.drop_duplicates())


b = lambda v: P.fmt(R.boot(np.asarray(v, float)))
pc = lambda v: f"{100 * np.mean(v):.1f}"
TESTS = (("First study, plain RAG", "swap", QWEN, "plain|agent", "plain+PR|agent"), ("First study, best agent", "swap", QWEN, "agent|agent", "agent+PR|agent"), ("First study, other 998, plain RAG", "order_hotpot", QWEN, "plain|paper", "repaired|paper"),
         ("First study, other 998, plain RAG", "order_hotpot", LLAMA, "plain|paper", "repaired|paper"), ("Wikipedia, plain RAG", "wiki_plain", QWEN, "before", "after"), ("Wikipedia, best agent", "wiki_agent", QWEN, "before", "after"), ("Wikipedia, BM25", "wiki_wiki", QWEN, "before", "after"),
         ("Wikipedia, BM25", "wiki_wiki", LLAMA, "before", "after"), ("Second study, plain RAG", "main_system", QWEN, "plain", "plain+"), ("Second study, full agent", "main_system", QWEN, "own", "own+"), ("Second study, plain RAG*", "baseline_b", QWEN, "plain", "plain+"),
         ("Second study, two searches*", "baseline_b", QWEN, "own", "own+"), ("Second study, Title Anchors", "main_system", QWEN, "walk", "walk+"), ("2Wiki, 987", "2wikimultihopqa", QWEN, "original", "main"), ("2Wiki, 987", "2wikimultihopqa", LLAMA, "original", "main"),
         ("2Wiki, 736", "order_2wiki", QWEN, "original|paper", "one|paper"), ("2Wiki, 736", "order_2wiki", LLAMA, "original|paper", "one|paper"), ("2Wiki, Title Anchors", "anchors_2wiki", QWEN, "walk", "walk+"), ("MuSiQue", "musique", QWEN, "original", "main"), ("MuSiQue", "musique", LLAMA, "original", "main"))


def answers(d, L, J):
    em, fu, ln = piv(d, "swap"), piv(d, "swap", "full"), piv(d, "swap", "len")
    cells = ("plain|plain", "plain|agent", "agent|plain", "agent|agent")
    L += ["## 1. Exchange test, 1,500 questions: further measures", "", "| evidence / prompt | EM | F1 | precision | recall | contains | words, mean | words, median | over 10 words | seconds per answer | prompt tokens |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in cells:
        x = d[(d.test == "swap") & (d.arm == c)]
        L.append(f"| {c} | " + " | ".join(pc(x[k]) for k in ("em", "f1", "prec", "rec", "cont")) + f" | {x.len.mean():.1f} | {x.len.median():.0f} | {pc(x.len > 10)} | {x.sec.mean():.1f} | {x.ptok.mean():.0f} |")
    L += ["", "| effect on | as published | evidence only | prompt only |", "|---|---|---|---|"]
    for k, t in (("em", "EM"), ("f1", "F1"), ("prec", "precision"), ("rec", "recall"), ("cont", "contains")):
        q = piv(d, "swap", k)
        L.append(f"| {t} | {b(q[cells[3]] - q[cells[0]])} | {b(q[cells[3]] - q[cells[1]])} | {b(q[cells[1]] - q[cells[0]])} |")
    J["length"] = {c: [float(np.mean((ln[c] > lo) & (ln[c] <= hi))) for lo, hi in ((-1, 1), (1, 2), (2, 3), (3, 5), (5, 10), (10, 20), (20, 999))] for c in cells[:2]}
    L += ["", "share of answers with 1 / 2 / 3 / 4-5 / 6-10 / 11-20 / more than 20 words, evidence of plain RAG: " + "; ".join(f"{c.split('|')[1]} prompt " + " / ".join(f"{100 * v:.1f}" for v in J["length"][c]) for c in cells[:2])]
    meta = d[(d.test == "swap") & (d.arm == cells[0])].set_index("qid")
    L += ["", "| group | questions | EM: " + " | ".join(cells) + " | evidence effect | prompt effect | as published |", "|---|---|" + "---|" * 7]
    for col, ks in (("type", ("bridge", "comparison")), ("level", ("easy", "medium", "hard")), ("sample", (0, 1, 2))):
        for k in ks:
            m = (meta[col] == k).reindex(em.index)
            L.append(f"| {col} {k} | {int(m.sum())} | " + " | ".join(pc(em[c][m]) for c in cells) + f" | {b((em[cells[3]] - em[cells[1]])[m])} | {b((em[cells[1]] - em[cells[0]])[m])} | {b((em[cells[3]] - em[cells[0]])[m])} |")
    L += ["", "## 2. Who holds the complete evidence, and the exact match that follows (same prompt, same reader)", "", "| study | complete in | questions | share | EM plain RAG | EM agent | agent minus plain RAG |", "|---|---|---|---|---|---|---|"]
    J["state2"] = {}
    for name, e, f, p, a in (("first", em, fu, cells[1], cells[3]), ("second, same number of passages", piv(d, "main_system"), piv(d, "main_system", "full"), "plain", "own"), ("second, two searches", piv(d, "baseline_b"), piv(d, "baseline_b", "full"), "plain", "own")):
        for lab, x, y in (("both", 1, 1), ("plain RAG only", 1, 0), ("agent only", 0, 1), ("neither", 0, 0)):
            m = (f[p] == x) & (f[a] == y)
            J["state2"][f"{name}|{lab}"] = [int(m.sum()), 100 * e[p][m].mean(), 100 * e[a][m].mean()]
            L.append(f"| {name} | {lab} | {int(m.sum())} | {pc(m)} | {pc(e[p][m])} | {pc(e[a][m])} | {b((e[a] - e[p])[m])} |")
    L += ["", "## 3. PairRepair, every answer test, further measures", "", "| test | reader | questions | complete evidence | EM | F1 | contains | gain evidence | gain EM | gain F1 | gain contains | wrong to right | right to wrong |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    S, J["tests"] = ["", "| test | reader | already complete: share, EM | completed by the repair: share, EM | still incomplete: share, EM | lost: share |", "|---|---|---|---|---|---|"], []
    for name, t, rd, x, y in TESTS:
        M = {k: piv(d, t, k, rd) for k in ("full", "em", "f1", "cont")}
        v = {k: (m[x], m[y]) for k, m in M.items()}
        e0, e1, f0, f1 = *v["em"], *v["full"]
        L.append(f"| {name} | {rd} | {len(e0)} | " + " | ".join(f"{pc(a)} -> {pc(c)}" for a, c in v.values()) + " | " + " | ".join(b(c - a) for a, c in v.values()) + f" | {int((e1 > e0).sum())} | {int((e1 < e0).sum())} |")
        part = {"already": (f0 == 1) & (f1 == 1), "completed": (f0 == 0) & (f1 == 1), "still": (f0 == 0) & (f1 == 0), "lost": (f0 == 1) & (f1 == 0)}
        cell = lambda m: f"{pc(m)}%, {pc(e0[m])} -> {pc(e1[m])}"
        S.append(f"| {name} | {rd} | " + " | ".join(cell(part[k]) for k in ("already", "completed", "still")) + f" | {pc(part['lost'])}% |")
        J["tests"].append({"name": name, "reader": rd, "evidence": R.boot(f1 - f0), "em": R.boot(e1 - e0), **{k: [100 * m.mean(), 100 * e0[m].mean(), 100 * e1[m].mean()] for k, m in part.items()}})
    L += S
    x, y = (np.array([t[k][0] for t in J["tests"] if "Anchors" not in t["name"]]) for k in ("evidence", "em"))
    J["slope"], J["r"] = float(x @ y / (x @ x)), float(np.corrcoef(x, y)[0, 1])
    L += ["", f"Over the {len(x)} tests without Title Anchors: EM gain per point of evidence gain {J['slope']:.2f} (line through the origin), correlation {J['r']:.2f}. The tests share questions, so this is a description and not a test."]
    L += ["", "## 4. By type of question", "", "| test | reader | type | questions | complete evidence | EM | gain EM | gain F1 |", "|---|---|---|---|---|---|---|---|"]
    J["types"] = []
    for name, t, rd, x, y in TESTS:
        if "Anchors" in name or t == "order_2wiki" or t in ("wiki_plain", "wiki_agent"):
            continue
        q = d[(d.test == t) & (d.reader == rd) & (d.arm == x)].set_index("qid").type
        M = {k: piv(d, t, k, rd) for k in ("full", "em", "f1")}
        for k in sorted(set(q)):
            i = q.index[q == k]
            J["types"].append({"name": name, "reader": rd, "type": k, "n": len(i), "em": R.boot((M["em"][y] - M["em"][x])[i])})
            L.append(f"| {name} | {rd} | {k} | {len(i)} | {pc(M['full'][x][i])} -> {pc(M['full'][y][i])} | {pc(M['em'][x][i])} -> {pc(M['em'][y][i])} | {b((M['em'][y] - M['em'][x])[i])} | {b((M['f1'][y] - M['f1'][x])[i])} |")
    L += ["", "## 5. Where the remaining errors are (percent of all questions)", "", "| system | right | wrong although the evidence is complete: contains the reference | some words shared | nothing shared | wrong and evidence incomplete |", "|---|---|---|---|---|---|"]
    J["errors"] = []
    for name, t, rd, x, y in [z for z in TESTS if z[2] == QWEN and z[1] != "order_2wiki" and z[1] != "order_hotpot" and z[1] not in ("wiki_plain", "wiki_agent")]:
        for lab, arm in ((name, x), (name + " + PairRepair", y)):
            z = d[(d.test == t) & (d.reader == rd) & (d.arm == arm)]
            w, c = z.em == 0, z.full == 1
            v = [100 * float(m.mean()) for m in (~w, w & c & (z.cont == 1), w & c & (z.cont == 0) & (z.f1 > 0), w & c & (z.cont == 0) & (z.f1 == 0), w & ~c)]
            J["errors"].append([lab, *v])
            L.append(f"| {lab} | " + " | ".join(f"{k:.1f}" for k in v) + " |")


# ---- evidence: links, ranks, margins ----
def places():
    """-> name, corpus, start -> [(question, evidence, gold)], dense vectors (passages, questions) or None"""
    C, gold = P.corpus()
    data = {s: R.load(v) for s, v in R.EVIDENCE.items()}
    halves = R.held_out(data["agent"])
    yield "First study", C, {f"{s}, {h}": [(R.parse_plain(data["plain"][q]["prompt"])[1], P.evidence(C, v, data[s][q]["prompt"])[1], {C.first[t] for t in gold[q] if t in C.first}) for q in halves[h] if all(data[e][q]["prompt"] for e in data)]
                             for h in ("held out", "explored") for s, v in R.EVIDENCE.items()}, None
    log = E.logs()
    _, art, gold = E.questions()
    pieces, at = [(t, x) for t, text in art.items() for x in E.cut(text)], {}
    n = collections.Counter()
    for i, (t, _) in enumerate(pieces):
        at[f"{t}_{n[t]}"] = i
        n[t] += 1
    C, z = P.Corpus(pieces), np.load(E.DATA / "all-minilm.npz")
    docs, qs, ids, Q = z["docs"], dict(zip(z["ids"].tolist(), z["qs"])), sorted(log["baseline_a"]), {"plain": [], "agent": []}
    for q in ids:
        five, own = E.held(log["baseline_a"][q], at), E.held(log["main_system"][q], at)
        rank = [int(i) for i in np.argsort(-(docs @ qs[q]), kind="stable")[:40]]
        text = log["baseline_a"][q]["question"]
        Q["plain"].append((text, [*five, *(i for i in rank if i not in five)][: len(own)], gold[q]))
        Q["agent"].append((text, own, gold[q]))
    yield "Second study", C, Q, (docs, np.array([qs[q] for q in ids]))
    for s in ("2wikimultihopqa", "musique"):
        C, Q = W.load(s)
        bm, hy = W.ranks(C, Q, s, "")
        z = np.load(W.DATA / f"{s}_{W.EMBED}.npz")
        yield W.SETS[s], C, {"BM25": [(x["q"], p[: W.K], x["gold"]) for x, p in zip(Q, bm)], "hybrid": [(x["q"], p[: W.K], x["gold"]) for x, p in zip(Q, hy)]}, (z["docs"], z["qs"])


def evidence(L, J):
    I = ["", "## 6. Link index", "", "| collection | passages | links | per passage | without outgoing link, % | never named, % | named by more than 60 | most often named |", "|---|---|---|---|---|---|---|---|"]
    Z = ["", "## 7. What the repair can reach and what it picks (the method's own links, 60 limit included)", "", "| collection | start | questions | incomplete | of these, one article missing, % | all missing articles one link away, % | missing articles one link away, % | candidates, median | acts, %: all / incomplete / complete | added passage is a missing gold article, %: all changes / incomplete questions | selection time, ms: median / 95% |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    K = ["", "## 8. Rank of the added gold passage in the full search result, where the repair added one", "", "| collection | start | search | cases | median rank | within 10 | 20 | 30 | 100 | 1,000, % |", "|---|---|---|---|---|---|---|---|---|---|"]
    G = ["", "## 9. Added passage is a missing gold article, by the margin of the gap check (pair score minus best pair held)", "", "| collection | start | 0-0.1 | 0.1-0.2 | 0.2-0.3 | 0.3-0.4 | over 0.4 |", "|---|---|---|---|---|---|---|"]
    H = ["", "## 10. The limit of 60 for following links backwards, exploration half of the first study", "", "| limit | complete evidence after PairRepair, plain RAG | best agent | candidates, median, plain RAG | best agent |", "|---|---|---|---|---|"]
    J["rank"], J["margin"], J["reach"] = {}, {}, {}
    for name, C, starts, vec in places():
        inn = np.array([len(x) for x in C.inn])
        I.append(f"| {name} | {C.n:,} | {sum(map(len, C.out)):,} | {np.mean([len(x) for x in C.out]):.1f} | {pc([not x for x in C.out])} | {pc(inn == 0)} | {int((inn > P.HUB).sum())} | {inn.max():,} |")
        label = (lambda i: C.title[i]) if name == "Second study" else (lambda i: i)
        for s, Q in starts.items():
            r, ms = [], []
            for k, (q, S, g) in enumerate(Q):
                C._cand.clear()
                t0 = time.perf_counter()
                cand, held = P.candidates(C, q, S)
                top = max(cand, key=lambda c: c["pair"]) if cand else None
                ms.append(1000 * (time.perf_counter() - t0))
                miss = set(g) - {label(i) for i in S}
                near = miss & {label(c["j"]) for c in cand}
                x = {"miss": len(miss), "near": len(near), "cand": len(cand), "act": bool(top) and top["pair"] > held}
                if x["act"]:
                    j, bm = top["j"], C.bm25(q)
                    x |= {"margin": top["pair"] - held, "gold": label(j) in miss, "bm": int((bm > bm[j]).sum()) + 1}
                    if vec is not None:
                        v = vec[0] @ vec[1][k]
                        x["dense"] = int((v > v[j]).sum()) + 1
                r.append(x)
            f = pd.DataFrame(r)
            inc, act = f[f.miss > 0], f[f.act]
            J["reach"][f"{name}|{s}"] = pc(inc.near == inc.miss)
            Z.append(f"| {name} | {s} | {len(f)} | {len(inc)} | {pc(inc.miss == 1)} | {pc(inc.near == inc.miss)} | {100 * inc.near.sum() / inc.miss.sum():.1f} | {f.cand.median():.0f} | {pc(f.act)} / {pc(inc.act)} / {pc(f[f.miss == 0].act)} | {pc(act.gold)} / {pc(act[act.miss > 0].gold)} | {np.median(ms):.1f} / {np.percentile(ms, 95):.1f} |")
            won = act[act.gold.astype(bool)]
            for c, t in (("bm", "BM25"), ("dense", "dense")):
                if c in won:
                    v = won[c].to_numpy(float)
                    J["rank"][f"{name}|{s}|{t}"] = sorted(v.tolist())
                    K.append(f"| {name} | {s} | {t} | {len(v)} | {np.median(v):.0f} | " + " | ".join(f"{100 * np.mean(v <= n):.0f}" for n in (10, 20, 30, 100, 1000)) + " |")
            bins = [act[(act.margin > lo) & (act.margin <= hi)].gold.astype(float) for lo, hi in ((0, .1), (.1, .2), (.2, .3), (.3, .4), (.4, 9))]
            J["margin"][f"{name}|{s}"] = [[100 * x.mean(), len(x)] for x in bins]
            G.append(f"| {name} | {s} | " + " | ".join(f"{pc(x)} ({len(x)})" for x in bins) + " |")
        if name == "First study":
            keep = P.HUB
            for limit in (0, 10, 30, 60, 120, 10 ** 9):
                P.HUB, v = limit, {}
                for s in R.EVIDENCE:
                    hit, n = [], []
                    for q, S, g in starts[f"{s}, explored"]:
                        C._cand.clear()
                        n.append(len(P.candidates(C, q, S)[0]))
                        for j, i in P.pick("gap", C, q, S):
                            S = P.change(S, j, i)[0]
                        hit.append(g <= set(S))
                    v[s] = pc(hit), f"{np.median(n):.0f}"
                H.append(f"| {limit if limit < 10 ** 9 else 'none'} | {v['plain'][0]} | {v['agent'][0]} | {v['plain'][1]} | {v['agent'][1]} |")
            P.HUB = keep
    L += I + Z + K + G + H


def cost(L):
    L += ["", "## 11. Cost of the second study's systems, from its released logs (gpt-4o-mini, 1,000 questions)", "", "| system | model calls | input tokens | output tokens | seconds, median | EM | F1 |", "|---|---|---|---|---|---|---|"]
    for s, log in E.logs().items():
        v = list(log.values())
        L.append(f"| {E.SYSTEMS[s][0]} | {np.mean([E.calls(s, x) for x in v]):.1f} | {np.mean([x['input_tokens'] for x in v]):.0f} | {np.mean([x['output_tokens'] for x in v]):.0f} | {np.median([x['total_latency_ms'] for x in v]) / 1000:.1f} | {pc([R.em(x['final_answer'], x['gold_answer']) for x in v])} | {pc([R.f1(x['final_answer'], x['gold_answer']) for x in v])} |")


def main() -> int:
    L, J = ["# Deeper views of the finished tests", "", "Saved answers only. Everything here was computed after the verdicts were known: descriptive, no claim rests on it alone."], {}
    collect()
    d = pd.DataFrame(rows)
    d[["em", "f1", "prec", "rec", "cont", "len"]] = [measures(a, g) for a, g in zip(d.ans, d.gold)]
    L += [f"{len(d):,} graded answers (an answer used in several comparisons counts each time).", ""]
    answers(d, L, J)
    evidence(L, J)
    cost(L)
    out = R.REPORTS / "DEEPER_ANALYSIS.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    (R.TABLES / "deeper_analysis.json").write_text(json.dumps(J, default=float), encoding="utf-8")
    print("\n".join(L) + f"\n\n-> reports/{out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
