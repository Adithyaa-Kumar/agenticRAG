#!/usr/bin/env python3
"""Attempt 4: does an answer-first reader hide the value of better evidence, and does an output structure built from the diagnosed chains fix it?
Readers (same instructions, same JSON fields unless stated):
  paper    the prompt of arXiv 2606.21553: the answer comes first, the reasoning after it
  reason   the same fields, reasoning first and answer last. Known idea (arXiv 2610.12056); used as control
  chains   one field per chain found by repair_set.py (passage named in the question -> its best linked partner), then the comparison, then the answer
Stage 1, rules in reports/CHAIN_READER_RULES.md: bridge-comparison questions of the used 2WikiMultiHopQA set. Exploration, not a final result.
python scripts\\chain_reader.py            about 800 new calls, resumable; needs the saved answers of repair_set.py and pair_repair_wide.py"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import time
import urllib.request

import numpy as np

import pair_repair as P
import pair_repair_wide as W
import repair_set as Z
import reproduce_ablation_paper as R

MODEL, MAX_CHAINS = "qwen2.5:7b", 4
SHAPE = '''{
  "answer": "...",
  "confidence": "high|medium|low",
  "reasoning": "short chain of thought citing evidence titles",
  "evidence_conflict": false,
  "reason": null
}'''
CELLS = [("original", "paper"), ("one", "paper"), ("set", "paper"), ("original", "reason"), ("set", "reason"), ("set", "chains"), ("ceiling", "paper"), ("ceiling", "reason")]
EV = {"original": "hybrid search", "one": "PairRepair", "set": "repair set", "ceiling": "missing gold inserted"}
RD = {"paper": "answer first (paper)", "reason": "reasoning first", "chains": "chain by chain (ours)"}


def chains(C: P.Corpus, question: str, S: list[int]) -> list[tuple[int, int | None]]:
    """Every passage named in the question with its best linked partner in the evidence. No gold labels are used."""
    w = {x: C.idf(x) for x in set(C.stems(question))}
    name = {i: tuple(P.words(C.title[i].split(" (")[0])) for i in S}
    named = [i for i in dict.fromkeys(S) if i in C.named_in(question)]

    def inside(a, b):                                                     # "Heart" inside "The Heart of Doreon"
        return len(a) < len(b) and any(b[k: k + len(a)] == a for k in range(len(b) - len(a) + 1))

    out = []
    for a in [i for i in named if not any(inside(name[i], name[j]) for j in named)][:MAX_CHAINS]:
        near = [p for p in dict.fromkeys(S) if p != a and p not in named and (p in C.out[a] or a in C.out[p])]
        out.append((a, min(near, key=lambda p: (-round(sum(w[x] for x in sorted(w.keys() & (C.set[a] | C.set[p]))), 9), p), default=None)))
    return out


def shape(reader: str, C: P.Corpus, question: str, S: list[int]) -> str:
    if reader == "paper":
        return SHAPE
    found = chains(C, question, S) if reader == "chains" else []
    if not found:
        return ('{\n  "reasoning": "short chain of thought citing evidence titles",\n  "evidence_conflict": false,\n  "reason": null,\n  "confidence": "high|medium|low",\n  "answer": "..."\n}')
    f = {}
    for n, (a, p) in enumerate(found, 1):
        f[f"chain_{n}"] = f"start at {C.title[a]}" + (f", likely next passage {C.title[p]}" if p is not None else "") + ": state the fact the question needs"
    f["compare"] = "put the facts of the chains together and check what the question asks for"
    f["answer"] = "..."
    return json.dumps(f, ensure_ascii=False, indent=2)


def prompt(t: tuple[str, str], C: P.Corpus, x: dict, S: list[int], reader: str) -> str:
    return W.prompt_of((t[0], t[1].replace(SHAPE, shape(reader, C, x["q"], S))), C, x["q"], S)


def kind(answer: str, x: dict) -> str:
    """What sort of answer is it? Descriptive only."""
    a, g, q = R.norm(answer), {R.norm(y) for y in x["answers"]}, R.norm(x["q"])
    if a in g:
        return "right"
    if not a or any(s in a for s in ("insufficient", "unknown", "not provided", "cannot", "no information", "not mentioned")) or a in ("low", "none", "null"):
        return "no answer"
    if a in ("yes", "no"):
        return "wrong yes/no"
    return "wrong choice from the question" if a in q else "something the question did not offer"


def verdicts(mask: tuple, ev: tuple, ch: tuple) -> tuple[str, str, str]:
    """Fixed in reports/CHAIN_READER_RULES.md."""
    ok = lambda g, bar: g[0] >= bar and g[1] > 0
    a, b = ok(mask, 10.0) and ok(ev, 5.0), ok(ch, 5.0)
    return ("SUPPORTED" if a else "KILLED", "SURVIVES" if b else "KILLED", "go to stage 2 with " + " and ".join([n for n, k in (("the hidden-evidence finding", a), ("the chain reader", b)) if k]) if a or b else "attempt 4 is over, look for the next gap")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--saved", action="store_true", help="use the saved answers only; Ollama is not needed")
    a = ap.parse_args()
    a.host = "" if a.saved else a.host
    if not a.saved:
        try:
            with urllib.request.urlopen(a.host + "/api/tags", timeout=10) as r:
                if MODEL not in {m["name"] for m in json.loads(r.read())["models"]}:
                    print(f"[FAIL] run: ollama pull {MODEL}")
                    return 2
        except OSError as e:
            print(f"[FAIL] Ollama is not running: {e!r}")
            return 2
    C, Q = W.load(Z.SET)
    hy, t = W.ranks(C, Q, Z.SET, a.host)[1], W.template()
    if t[1].count(SHAPE) != 1:
        raise SystemExit("[FAIL] the paper's output shape was not found in its prompt")
    key, log = lambda p: hashlib.sha256(p.encode()).hexdigest()[:24], R.TABLES / "chain_reader_qwen2.5_7b.jsonl"
    done = {}
    for f in ("wide_qwen2.5_7b.jsonl", "repair_set_qwen2.5_7b.jsonl", log.name):
        done.update(P.read_log(R.TABLES / f, lambda x: x["key"]))
    rows, back = [], 0
    for n, (x, pool) in enumerate(zip(Q, hy)):
        if x["type"] != Z.KIND or len(W.prompt_of(t, C, x["q"], pool[: W.K])) / 3.5 > P.MAX_TOK:
            continue
        E = {"original": pool[: W.K], "one": W.build_arm("main", C, x, pool), "set": Z.repair_set(C, x["q"], pool[: W.K])}
        if n < 500:
            E["ceiling"] = W.build_arm("ceiling", C, x, pool)
        for arm, b in (("one", "original"), ("ceiling", "original"), ("set", "one")):
            if arm in E and len(W.prompt_of(t, C, x["q"], E[arm])) / 3.5 > P.MAX_TOK:
                E[arm], back = E[b], back + 1
        rows.append((x, E, {(e, r): prompt(t, C, x, E[e], r) for e, r in CELLS if e in E}))
    lost = sum(key(p) not in done for _, _, pr in rows for (e, r), p in pr.items() if r == "paper")
    if lost:
        print(f"[FAIL] {lost} saved answers are missing in {R.TABLES}. Run scripts/repair_set.py first.")
        return 1
    todo = {key(pr[c]): (x["id"], c, pr[c]) for c in CELLS for x, _, pr in rows if c in pr and key(pr[c]) not in done}
    print(f"{len(rows)} questions, calls to do {len(todo)}", flush=True)
    t0 = time.perf_counter()
    if todo:
        with log.open("a", encoding="utf-8") as f:
            f.write("\n" if f.tell() else "")
            for i, (k, (qid, c, p)) in enumerate(todo.items(), 1):
                done[k] = {"key": k, "evidence": c[0], "reader": c[1], "qid": qid, **R.ask(a.host, MODEL, "agent", p)}
                f.write(json.dumps(done[k], ensure_ascii=False) + "\n")
                f.flush()
                if i in (10, 50) or i % 100 == 0 or i == len(todo):
                    el = time.perf_counter() - t0
                    print(f"  {i}/{len(todo)}  {el / i:.1f} s per call  about {el / i * (len(todo) - i) / 60:.0f} min left", flush=True)

    ans = {c: [(x, R.parse_answer("agent", done[key(pr[c])]["response"])) for x, _, pr in rows if c in pr] for c in CELLS}
    em = {c: np.array([W.best(R.em, y, x["answers"]) for x, y in v]) for c, v in ans.items()}
    full = {e: np.array([x["gold"] <= set(E[e]) for x, E, _ in rows if e in E]) for e in EV}
    half = np.array(["ceiling" in E for _, E, _ in rows])
    L = ["# Attempt 4, stage 1: does answering first hide the value of better evidence?", "",
         f"{len(rows)} bridge-comparison questions of 2WikiMultiHopQA, {MODEL}, hybrid search start. Exploration set. Blind guessing between the two options scores about 47.", "",
         "| evidence | reader | questions | all gold evidence | EM | F1 |", "|---|---|---|---|---|---|"]
    for c in CELLS:
        f1 = np.mean([W.best(R.f1, y, x["answers"]) for x, y in ans[c]])
        L.append(f"| {EV[c[0]]} | {RD[c[1]]} | {len(em[c])} | {100 * full[c[0]].mean():.1f} | {100 * em[c].mean():.1f} | {100 * f1:.1f} |")
    gain = {r: em["set", r] - em["original", r] for r in ("paper", "reason")}
    mask, ev, ch = R.boot(gain["reason"] - gain["paper"]), R.boot(gain["reason"]), R.boot(em["set", "chains"] - em["set", "reason"])
    v = verdicts(mask, ev, ch)
    L += ["", f"value of the repair set (EM, set minus original): answer first {P.fmt(R.boot(gain['paper']))}, reasoning first {P.fmt(ev)}",
          f"order alone (EM, reasoning first minus answer first): original evidence {P.fmt(R.boot(em['original', 'reason'] - em['original', 'paper']))}, repair set {P.fmt(R.boot(em['set', 'reason'] - em['set', 'paper']))}",
          f"missing gold inserted (EM, minus original on the same {int(half.sum())} questions): answer first {P.fmt(R.boot(em['ceiling', 'paper'] - em['original', 'paper'][half]))}, reasoning first {P.fmt(R.boot(em['ceiling', 'reason'] - em['original', 'reason'][half]))}", "",
          f"**A. ANSWERING FIRST HIDES THE EVIDENCE GAIN: {v[0]}**   difference between the two gains {P.fmt(mask)} (needs at least +10, interval above 0), and the gain with reasoning first {P.fmt(ev)} (needs at least +5, interval above 0)",
          f"**B. CHAIN READER: {v[1]}**   minus reasoning first, same evidence: {P.fmt(ch)} (needs at least +5, interval above 0)", f"**NEXT: {v[2]}**", "",
          "### What sort of answers are these? (percent)", "", "| evidence | reader | right | wrong choice from the question | wrong yes/no | something the question did not offer | no answer |", "|---|---|---|---|---|---|---|"]
    for c in CELLS:
        k = collections.Counter(kind(y, x) for x, y in ans[c])
        L.append(f"| {EV[c[0]]} | {RD[c[1]]} | " + " | ".join(f"{100 * k[s] / len(ans[c]):.0f}" for s in ("right", "wrong choice from the question", "wrong yes/no", "something the question did not offer", "no answer")) + " |")
    n = collections.Counter(len(chains(C, x["q"], E["set"])) for x, E, _ in rows)
    L += ["", f"chains given to the reader: {dict(sorted(n.items()))}; prompts that did not fit: {back}; unfinished answers: {sum(done[key(p)].get('finish') in ('length', 'repeat_limit') for _, _, pr in rows for p in pr.values())}", "",
          "### Five answers to read (repair set, answer first -> chain by chain)", ""]
    for (x, y), (_, z) in list(zip(ans["set", "paper"], ans["set", "chains"]))[:5]:
        L.append(f"- {x['q']} Gold: {x['answers'][0]}. Answer first: {y[:80]!r}. Chain by chain: {z[:80]!r}.")
    text = "\n".join(L) + "\n"
    R.REPORTS.mkdir(parents=True, exist_ok=True)
    (R.REPORTS / "CHAIN_READER_STAGE1.md").write_text(text, encoding="utf-8")
    print("\n" + text + "\n-> reports/CHAIN_READER_STAGE1.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
