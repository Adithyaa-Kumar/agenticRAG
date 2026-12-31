#!/usr/bin/env python3
"""Attempt 4, stage 2 (final test, unused questions): does answering before reasoning hide the value of better evidence?
Readers:   paper   JSON of arXiv 2606.21553, answer first        reason  the same fields, answer last
           direct  one line, "Answer: ..."                        think   short reasoning in plain text, then "Answer: ..."
Part 2wiki:  749 questions of 2WikiMultiHopQA (dev) that no part of this project has used; evidence: hybrid search, one change, repair set
Part hotpot: 1,000 unused held-out HotpotQA questions; evidence of the paper's plain RAG and best agent, and plain RAG after PairRepair
Rules in reports/ANSWER_ORDER_RULES.md, fixed before the run.
python scripts\\answer_order.py --part 2wiki      then      python scripts\\answer_order.py --part hotpot         (resumable; --n 5 for a trial)
Second model: python scripts\\answer_order.py --part 2wiki --short --model llama3.1:8b      (JSON readers only; verdict 2b then needs +2)
Second model, both claims: python scripts\\answer_order.py --part hotpot --answer-first --model llama3.1:8b --rest 3 --max-temp 78      (rules in reports/SECOND_MODEL_RULES.md)"""
from __future__ import annotations

import argparse
import ast
import collections
import csv
import hashlib
import json
import re
import time
import urllib.request

import numpy as np

import chain_reader as G
import pair_repair as P
import pair_repair_wide as W
import repair_set as Z
import reproduce_ablation_paper as R
from wiki_answers import cool

URL = "https://raw.githubusercontent.com/iai-group/sigir2026-metarag/b5421e227ef837d6046d09aa8e0a378c0cc56de2/code/sim-rag/data/"
FILES = {"2wiki_dev500.json": "af1f9b64b5d6b1e1653792acd2b999264928d49e6310bb324f84690fb79d2bcf", "original/2wikimultihopqa_dev.csv": "afe808bbbfcb9f7dc98b880ad9cff62730c29e537a94015161a8801d6f15bb25"}
FRESH, READERS = "2wiki_fresh", {"paper": "JSON, answer first (paper)", "reason": "JSON, reasoning first", "direct": "one line, answer only", "think": "text, reasoning first"}
TAIL = {"direct": "Give only the final answer, as short as possible.\nAnswer:",
        "think": "First write one short paragraph of reasoning that cites passage titles. Then, on the last line, write \"Answer:\" followed by the final answer, as short as possible."}


def fetch(name: str):
    p = W.DATA / name.split("/")[-1]
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        print(f"downloading {p.name} ...", flush=True)
        urllib.request.urlretrieve(URL + name, p.with_suffix(".part"))
        p.with_suffix(".part").replace(p)
    if R.sha(p) != FILES[name]:
        raise SystemExit(f"[FAIL] hash mismatch for {p}; delete that file and rerun")
    return p


def fresh() -> tuple[P.Corpus, list[dict]]:
    """Every dev question not used before whose gold passages are in the joined corpus (the 6,119 earlier passages plus those of 500 other dev questions)."""
    old = W.fetch("2wikimultihopqa_corpus.json")
    text = {x["title"]: x["text"] for x in old}
    for q in json.loads(fetch("2wiki_dev500.json").read_text(encoding="utf-8")):
        for t, s in q["context"]:
            text.setdefault(t, " ".join(s))
    C, used, out = P.Corpus(list(text.items())), {x["_id"] for x in W.fetch("2wikimultihopqa.json")}, []
    with fetch("original/2wikimultihopqa_dev.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            g = set(ast.literal_eval(r["Documents"]))
            if r["ID"] not in used and g <= text.keys():
                out.append({"id": r["ID"], "q": r["Question"], "answers": ast.literal_eval(r["Answers"]), "gold": {C.first[t] for t in g}, "type": "two-chain" if len(g) == 4 else "one-chain or comparison"})
    return C, sorted(out, key=lambda x: hashlib.sha256(x["id"].encode()).hexdigest())


def render(reader: str, head: str, body: str, tail: str, question: str) -> str:
    """head + passages + tail is the paper's prompt."""
    if reader in TAIL:
        return f"Answer the question using only the evidence.\n\nQuestion: {question}\n\nEvidence:\n{body}\n\n{TAIL[reader]}"
    if tail.count(G.SHAPE) != 1:
        raise SystemExit("[FAIL] the paper's output shape was not found in its prompt")
    return head + body + (tail if reader == "paper" else tail.replace(G.SHAPE, G.shape("reason", None, "", [])))


def parse(reader: str, text: str) -> str:
    if reader not in TAIL:
        return R.parse_answer("agent", text)
    m = list(re.finditer(r"answer\W*:", text, re.I))
    s = text[m[-1].end():] if m else text if reader == "direct" else ""   # reasoning without a final line is not an answer
    return next((x.strip(" *_`\"'") for x in s.strip().splitlines() if x.strip(" *_`\"'")), "")


def cells_2wiki(a) -> tuple[dict, dict, list, int]:
    C, Q = fresh()
    W.SETS = {**W.SETS, FRESH: "unused 2WikiMultiHopQA"}
    hy, t = W.ranks(C, Q, FRESH, a.host)[1], W.template()
    B, X, back = {}, {}, 0
    for x, pool in list(zip(Q, hy))[: a.n or None]:
        S = pool[: W.K]
        E = {"original": S, "one": W.build_arm("main", C, x, pool), "set": Z.repair_set(C, x["q"], S)}
        size = lambda S: len(W.prompt_of(t, C, x["q"], S)) / 3.5
        if size(S) > P.MAX_TOK:
            continue
        for arm, b in (("one", "original"), ("set", "one")):
            if size(E[arm]) > P.MAX_TOK:
                E[arm], back = E[b], back + 1
        X[x["id"]] = x
        for e, S in E.items():
            body = R.join_passages([(f"title={C.title[i]!r}", C.text[i]) for i in S])
            for r in READERS if e != "one" else ("paper", "reason"):
                B[e, r, x["id"]] = {"p": render(r, t[0].replace("<<Q>>", x["q"]), body, t[1], x["q"]), "full": x["gold"] <= set(S)}
    order = [("original", "paper"), ("set", "paper"), ("original", "reason"), ("set", "reason"), ("original", "direct"), ("set", "direct"), ("original", "think"), ("set", "think"), ("one", "paper"), ("one", "reason")]
    return B, X, order, back


def cells_hotpot(a) -> tuple[dict, dict, list, int]:
    C, gold = P.corpus()
    data = {e: R.load(s) for e, s in R.EVIDENCE.items()}
    used = {q for s in R.plan(500)[0] for q in s}
    ids = [q for q in R.held_out(data["agent"])["held out"] if q not in used and all(data[e][q]["prompt"] for e in data)]
    B, X, back = {}, {}, 0
    for q in ids[: a.n or None]:
        question = R.parse_plain(data["plain"][q]["prompt"])[1]
        head, _, tail = R.parse_agent(data["agent"][q]["prompt"])
        E = {}
        for e, s in R.EVIDENCE.items():
            ps, S = P.evidence(C, s, data[e][q]["prompt"])
            E[e] = ([(f"title={h!r}", x) for h, x in ps] if e == "plain" else ps, S)
        size = lambda ps: len(head + R.join_passages(ps) + tail) / 3.5
        if any(size(E[e][0]) > P.MAX_TOK for e in E):
            continue
        ps, S = E["plain"]
        for j, i in P.pick("gap", C, question, S):
            T, d = P.change(S, j, i)
            p2 = [x for k, x in enumerate(ps) if k != d] + [(f"title={C.title[j]!r}", C.text[j])]
            ps, S, back = (p2, T, back) if size(p2) <= P.MAX_TOK else (ps, S, back + 1)
        E["repaired"] = (ps, S)
        X[q] = {"id": q, "q": question, "answers": [data["agent"][q]["gold"]], "type": "all"}
        for e, (ps, S) in E.items():
            for r in ("paper", "reason"):
                B[e, r, q] = {"p": render(r, head, R.join_passages(ps), tail, question), "full": gold[q] <= {C.title[i] for i in S}}
    return B, X, [("plain", "paper"), ("agent", "paper"), ("plain", "reason"), ("agent", "reason"), ("repaired", "paper"), ("repaired", "reason")], back


def offered(x: dict) -> bool:
    """The question itself names the gold answer, or the answer is yes or no: a comparison, not a chain."""
    n = lambda t: " " + " ".join(re.findall(r"\w+", t.lower())) + " "
    return any(n(y) in (" yes ", " no ") or n(y) in n(x["q"]) for y in x["answers"])


def gate(two: tuple, every: tuple, line: tuple) -> list[str]:
    """Fixed order: each step counts only if the one before it passed."""
    a = two[0] >= 10 and two[1] > 0
    b = a and every[1] > 0
    return ["PASS" if a else "FAIL", "PASS" if b else "FAIL" if a else "NOT TESTED", ("PASS" if line[1] > 0 else "FAIL") if b else "NOT TESTED"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=("2wiki", "hotpot"), required=True)
    ap.add_argument("--n", type=int, default=0, help="first n questions only, for a trial")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--saved", action="store_true", help="use the saved answers only; Ollama is not needed")
    ap.add_argument("--short", action="store_true", help="the two JSON readers only (second model)")
    ap.add_argument("--answer-first", action="store_true", help="the paper's reader only (second model, part hotpot)")
    ap.add_argument("--rest", type=float, default=0, help="seconds of rest after every call, against heat")
    ap.add_argument("--max-temp", type=int, default=0, help="wait when the GPU reaches this temperature in C")
    a = ap.parse_args()
    if a.answer_first and a.part != "hotpot":
        ap.error("--answer-first is for --part hotpot")
    a.host = "" if a.saved else a.host
    if not a.saved:
        try:
            with urllib.request.urlopen(a.host + "/api/tags", timeout=10) as r:
                have = {m["name"].removesuffix(":latest") for m in json.loads(r.read())["models"]}
        except OSError as e:
            print(f"[FAIL] Ollama is not running: {e!r}")
            return 2
        for m in [a.model] + ([W.EMBED] if a.part == "2wiki" else []):
            if m.removesuffix(":latest") not in have:
                print(f"[FAIL] missing model. Run: ollama pull {m}")
                return 2
    B, X, order, back = (cells_2wiki if a.part == "2wiki" else cells_hotpot)(a)
    order = [c for c in order if not (a.short and c[1] in TAIL) and not (a.answer_first and c[1] != "paper")]
    kind = lambda r: "direct" if r in TAIL else "agent"
    key = lambda r, p: hashlib.sha256((("text|" if r in TAIL else "") + p).encode()).hexdigest()[:24]
    tag = re.sub(r"[^A-Za-z0-9.]", "_", a.model)
    log = R.TABLES / f"answer_order_{a.part}_{tag}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    done, todo = P.read_log(log, lambda x: x["key"]), {}
    for e, r in order:
        for q in X:
            p = B[e, r, q]["p"]
            if key(r, p) not in done:
                todo.setdefault(key(r, p), (e, r, q, p))
    print(f"{len(X)} questions, calls to do {len(todo)}", flush=True)
    t0 = time.perf_counter()
    if todo:
        with log.open("a", encoding="utf-8") as f:
            f.write("\n" if f.tell() else "")
            for i, (k, (e, r, q, p)) in enumerate(todo.items(), 1):
                done[k] = {"key": k, "evidence": e, "reader": r, "qid": q, **R.ask(a.host, a.model, kind(r), p)}
                f.write(json.dumps(done[k], ensure_ascii=False) + "\n")
                f.flush()
                if i in (10, 50) or i % 200 == 0 or i == len(todo):
                    el = time.perf_counter() - t0
                    print(f"  {i}/{len(todo)}  {el / i:.1f} s per call  about {el / i * (len(todo) - i) / 3600:.1f} h left", flush=True)
                if (a.rest or a.max_temp) and i < len(todo):
                    cool(a.rest, a.max_temp)

    ids = list(X)
    ans = {c: [parse(c[1], done[key(c[1], B[(*c, q)]["p"])]["response"]) for q in ids] for c in order}
    em = {c: np.array([W.best(R.em, y, X[q]["answers"]) for q, y in zip(ids, v)]) for c, v in ans.items()}
    f1 = {c: np.array([W.best(R.f1, y, X[q]["answers"]) for q, y in zip(ids, v)]) for c, v in ans.items()}
    two = np.array([X[q]["type"] == "two-chain" for q in ids])
    small, b = "TRIAL SIZE, NOT A RESULT: " if a.n else "", lambda d: P.fmt(R.boot(d))
    name = {"original": "hybrid search", "one": "PairRepair, one change", "set": "repair set", "plain": "paper's plain RAG", "agent": "paper's best agent", "repaired": "plain RAG after PairRepair"}
    L = [f"# Answer order, final test, part {a.part}", "", f"{len(ids)} unused questions" + (f", {int(two.sum())} of them two-chain" if two.any() else "") + f", {a.model}", "",
         "| evidence | reader | all gold evidence | EM | F1 |" + (" EM two-chain | EM others |" if two.any() else ""), "|---|---|---|---|---|" + ("---|---|" if two.any() else "")]
    for c in order:
        L.append(f"| {name[c[0]]} | {READERS[c[1]]} | {100 * np.mean([B[(*c, q)]['full'] for q in ids]):.1f} | {100 * em[c].mean():.1f} | {100 * f1[c].mean():.1f} |" + (f" {100 * em[c][two].mean():.1f} | {100 * em[c][~two].mean():.1f} |" if two.any() else ""))
    g = lambda new, old, r: em[new, r] - em[old, r]
    if a.part == "2wiki" and two.any():
        d1 = g("set", "original", "reason") - g("set", "original", "paper")
        d2 = None if a.short else g("set", "original", "think") - g("set", "original", "direct")
        v = gate(R.boot(d1[two]), R.boot(d1), (0, 0, 0) if a.short else R.boot(d2))
        L += ["", "gain from the repair set (EM, set minus original)", "", "| reader | all questions | two-chain | others |", "|---|---|---|---|"]
        L += [f"| {READERS[r]} | {b(g('set', 'original', r))} | {b(g('set', 'original', r)[two])} | {b(g('set', 'original', r)[~two])} |" for r in READERS if ("set", r) in em]
        L += ["", f"**1a. HIDDEN EVIDENCE, two-chain questions: {small}{v[0]}**   gain with reasoning first minus gain with answer first {b(d1[two])} (needs at least +10, interval above 0)",
              f"**1b. HIDDEN EVIDENCE, all question types: {small}{v[1]}**   {b(d1)} (needs the interval above 0)"]
        L += [] if a.short else [f"**1c. ALSO WITH PLAIN-TEXT PROMPTS: {small}{v[2]}**   {b(d2)} (needs the interval above 0)"]
        s, o = R.boot(g("set", "original", "reason")), R.boot(g("set", "one", "reason"))
        L += [f"**2a. REPAIR SET WITH REASONING FIRST: {small}{'PASS' if s[0] >= 2 and s[1] > 0 else 'FAIL'}**   minus original, all questions {P.fmt(s)} (needs at least +2, interval above 0)",
              f"**2b. BETTER THAN ONE CHANGE: {small}{'PASS' if o[1] > 0 and o[0] >= 2 * a.short else 'NOT SHOWN'}**   {P.fmt(o)} on all questions{' (needs at least +2, interval above 0)' if a.short else ''}, {b(g('set', 'one', 'reason')[two])} on two-chain questions"]
        L += ["", "### What sort of answers on two-chain questions? (percent)", "", "| evidence | reader | right | wrong choice from the question | wrong yes/no | something the question did not offer | no answer |", "|---|---|---|---|---|---|---|"]
        for c in [c for c in order if c[0] != "one"]:
            k = collections.Counter(G.kind(y, X[q]) for q, y, t in zip(ids, ans[c], two) if t)
            L.append(f"| {name[c[0]]} | {READERS[c[1]]} | " + " | ".join(f"{100 * k[s] / two.sum():.0f}" for s in ("right", "wrong choice from the question", "wrong yes/no", "something the question did not offer", "no answer")) + " |")
        # exploration, added 2026-12-29 after the qwen2.5:7b verdicts were known
        pick = np.array([offered(X[q]) for q in ids]) & ~two
        groups = {"two chains": two, "one comparison": pick, "one chain": ~two & ~pick, "all": two | True}
        L += ["", "### Exploration only, no claim (added after the first model's verdicts were known)", "", "| what | " + " | ".join(f"{k} ({int(m.sum())})" for k, m in groups.items()) + " |", "|---|" + "---|" * len(groups)]
        rows = {"one change minus original, answer first": g("one", "original", "paper"), "one change minus original, reasoning first": g("one", "original", "reason"), "repair set minus one change, answer first": g("set", "one", "paper"), "repair set minus one change, reasoning first": g("set", "one", "reason"),
                "repair set gain, reasoning first minus answer first, JSON": d1, "one change gain, reasoning first minus answer first, JSON": g("one", "original", "reason") - g("one", "original", "paper")}
        rows |= {} if a.short else {"repair set gain, reasoning first minus answer first, plain text": d2, "answer first: one line minus JSON, original evidence": em["original", "direct"] - em["original", "paper"]}
        L += [f"| {k} | " + " | ".join(b(d[m]) if m.any() else "-" for m in groups.values()) + " |" for k, d in rows.items()]
    if a.part == "hotpot" and a.answer_first:
        d, r = R.boot(g("agent", "plain", "paper")), R.boot(g("repaired", "plain", "paper"))
        L += ["", f"**M1. NO GAIN FROM THE AGENT'S EVIDENCE, SAME PROMPT: {small}{'SUPPORTED' if d[2] < 2 else 'NOT SUPPORTED'}**   agent minus plain RAG {P.fmt(d)} (needs the upper end below +2.0)",
              f"**M2. PAIRREPAIR ON PLAIN RAG: {small}{'PASS' if r[0] >= 2 and r[1] > 0 else 'FAIL'}**   {P.fmt(r)} (needs at least +2.0, interval above 0)", "", "Rules: reports/SECOND_MODEL_RULES.md"]
    elif a.part == "hotpot":
        ag = {r: R.boot(g("agent", "plain", r)) for r in ("paper", "reason")}
        word = lambda t: "HELPS" if t[1] > 0 else "HURTS" if t[2] < 0 else "NO DIFFERENCE SHOWN"
        L += ["", f"**3. THE AGENT'S EVIDENCE AGAINST PLAIN RAG'S, SAME PROMPT:** {small}answer first {P.fmt(ag['paper'])} {word(ag['paper'])}; reasoning first {P.fmt(ag['reason'])} {word(ag['reason'])}; change {b(g('agent', 'plain', 'reason') - g('agent', 'plain', 'paper'))}",
              f"**4. PAIRREPAIR ON PLAIN RAG:** {small}answer first {b(g('repaired', 'plain', 'paper'))}; reasoning first {b(g('repaired', 'plain', 'reason'))}; change {b(g('repaired', 'plain', 'reason') - g('repaired', 'plain', 'paper'))}",
              f"order alone (reasoning first minus answer first): plain RAG {b(em['plain', 'reason'] - em['plain', 'paper'])}, agent {b(em['agent', 'reason'] - em['agent', 'paper'])}"]
    fin = collections.Counter((c, done[key(c[1], B[(*c, q)]["p"])].get("finish")) for c in order for q in ids)
    L += ["", f"changes that did not fit: {back}; unfinished answers: " + (", ".join(f"{name[c[0]]} / {c[1]} {n}" for (c, x), n in fin.items() if x in ("length", "repeat_limit")) or "none") + "; empty answers: " + (", ".join(f"{name[c[0]]} / {c[1]} {sum(not y for y in v)}" for c, v in ans.items() if any(not y for y in v)) or "none")]
    text = "\n".join(L) + "\n"
    out = R.REPORTS / f"ANSWER_ORDER_{a.part}_{tag}{'_trial' if a.n else ''}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print("\n" + text + f"\n-> reports/{out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
