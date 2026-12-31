#!/usr/bin/env python3
"""PairRepair against and on top of the closest published method, the title-anchored entity walk of arXiv 2612.36692, rebuilt from its description.
Rules: reports/TITLE_ANCHOR_RULES.md, fixed before the run.
Needs once: python -m pip install spacy==3.8.*   and   python -m spacy download en_core_web_sm
python scripts\\title_anchor_compare.py --check      evidence only, no reader model
python scripts\\title_anchor_compare.py              answers, resumable (--data 2wikimultihopqa for one set, --rest 3 --max-temp 78 against heat, --n 5 for a trial)"""
from __future__ import annotations

import argparse
import collections
import json
import re
import time
import unicodedata

import numpy as np

import pair_repair as P
import pair_repair_wide as W
import reproduce_ablation_paper as R
from wiki_answers import append, cool, progress

SKIP = {"DATE", "TIME", "PERCENT", "MONEY", "QUANTITY", "ORDINAL", "CARDINAL"}
ANCHOR, SEEDS, NAME_MASS, TAU, ALPHA, STEPS = 30.0, 3, 0.1, 0.05, 0.7, 30       # the paper's primary settings
NEED = {"2wikimultihopqa": 10.0, "musique": 3.0}                               # half of the paper's Recall@5 gain over dense search
TITLED = {"2wikimultihopqa": 2878, "musique": 4100}                            # names that are a title, Table 1 of the paper; ours may differ by 5%
ARMS = {"hybrid": "hybrid search", "hybrid+": "hybrid search + PairRepair", "walk": "Title Anchors walk", "walk+": "Title Anchors walk + PairRepair"}


def norm(s: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def names(name: str, C: P.Corpus, Q: list[dict]) -> tuple[list[list[str]], list[list[str]]]:
    """names in every passage and question, saved after the first time"""
    f = W.DATA / f"{name}_names.json"
    if not f.exists():
        try:
            import spacy
            nlp = spacy.load("en_core_web_sm")
        except (ImportError, OSError):
            raise SystemExit("[FAIL] spaCy is missing. Run:\npython -m pip install \"spacy==3.8.*\"\npython -m spacy download en_core_web_sm") from None
        print(f"finding names in {C.n} passages of {W.SETS[name]} (processor only) ...", flush=True)
        get = lambda texts: [sorted({e for x in d.ents if x.label_ not in SKIP and len(e := norm(x.text)) > 1}) for d in nlp.pipe(texts, batch_size=64)]
        z = {"docs": get(f"{t}\n{x}" for t, x in zip(C.title, C.text)), "qs": get(x["q"] for x in Q)}
        f.with_suffix(".part").write_text(json.dumps(z), encoding="utf-8")
        f.with_suffix(".part").replace(f)
    z = json.loads(f.read_text(encoding="utf-8"))
    return z["docs"], z["qs"]


class Walk:
    def __init__(self, titles: list[str], docs: list[list[str]]):
        self.n = len(titles)
        self.id = {e: k for k, e in enumerate(sorted({e for d in docs for e in d}))}
        d = np.array([i for i, x in enumerate(docs) for _ in x], int)
        e = np.array([self.id[y] for x in docs for y in x], int)
        own = [{norm(t), norm(re.sub(r"\s*\([^)]*\)", "", t, count=1))} for t in titles]
        anchors = [(i, self.id[y]) for i, o in enumerate(own) for y in sorted(o) if y in self.id]           # also where the name was not found inside its own passage (their Eq. 2)
        ai, ae = np.array(anchors, int).reshape(-1, 2).T
        deg = np.bincount(d, minlength=self.n)
        self.d, self.e, self.down = d, e, 1.0 / deg[d]                        # passage -> name, only where it is mentioned
        self.ud, self.ue = np.r_[d, ai], np.r_[e, ae]                         # name -> passage, mentions and title anchors
        w = np.r_[np.ones(len(d)), np.full(len(ai), ANCHOR)]
        self.up = w / np.bincount(self.ue, w, minlength=len(self.id))[self.ue]
        self.titled = len(np.unique(ae))                                      # names with a title anchor
        self.alone = (deg == 0).astype(float)                                 # a passage without names keeps its mass

    def rank(self, cos: np.ndarray, qnames: list[str], k: int) -> list[int]:
        top = np.argsort(-cos, kind="stable")[:SEEDS]
        s = np.exp((cos[top] - cos[top[0]]) / TAU)
        found = [self.id[x] for x in qnames if x in self.id]
        ud, ue = np.zeros(self.n), np.zeros(len(self.id))
        ud[top] = (1 - NAME_MASS * bool(found)) * s / s.sum()
        ue[found] = NAME_MASS / max(len(found), 1)
        xd, xe = ud, ue
        for _ in range(STEPS):
            xd, xe = ((1 - ALPHA) * ud + ALPHA * (np.bincount(self.ud, self.up * xe[self.ue], minlength=self.n) + self.alone * xd),
                      (1 - ALPHA) * ue + ALPHA * np.bincount(self.e, self.down * xd[self.d], minlength=len(self.id)))
        return [int(i) for i in np.argsort(-xd, kind="stable")[:k]]


def fits(prompt: str) -> bool:
    return len(prompt) / 3.5 <= P.MAX_TOK


def repair(C: P.Corpus, q: str, S: list[int]) -> list[int]:
    """PairRepair with an exchange, so the size stays the same"""
    for j, i in P.pick("gap", C, q, S):
        d = max(k for k in range(len(S)) if S[k] != i)
        S = [*S[:d], *S[d + 1:], j]
    return S


def shorten(S: list[int], prompt) -> list[int]:
    """the last passages leave until the prompt fits the model's window; the same rule for every arm, no question is left out"""
    while not fits(prompt(S)):
        S = S[:-1]
    return S


def evidence(name: str, host: str, n: int):
    """-> corpus, questions, arm -> evidence per question, top 5 of dense search and walk, names with a title anchor, [shortened lists, repairs that did not fit]"""
    C, Q = W.load(name)
    hy = W.ranks(C, Q, name, host)[1]
    f = W.DATA / f"{name}_{W.EMBED}.npz"
    if not f.exists():
        if not host:
            raise SystemExit(f"[FAIL] {f.name} is missing; run without --saved while Ollama is running")
        print(f"embedding {C.n} passages of {W.SETS[name]} ...", flush=True)
        np.savez(f, docs=W.embed(host, [f"search_document: {t}\n{x}" for t, x in zip(C.title, C.text)]), qs=W.embed(host, ["search_query: " + x["q"] for x in Q]))
    z = np.load(f)
    docs, qs = z["docs"], z["qs"]
    dn, qn = names(name, C, Q)
    G, E, five = Walk(C.title, dn), collections.defaultdict(list), []
    m, t, odd = n or len(Q), W.template(), [0, 0]
    for x, e, qe, h in zip(Q[:m], qs, qn, hy):
        cos = docs @ e
        walk = G.rank(cos, qe, W.K)
        five.append(([int(i) for i in np.argsort(-cos, kind="stable")[:5]], walk[:5]))
        for arm, S in (("hybrid", h[: W.K]), ("walk", walk)):
            prompt = lambda S, q=x["q"]: W.prompt_of(t, C, q, S)
            S0 = shorten(S, prompt)
            S1 = repair(C, x["q"], S0)
            odd[0] += S0 != S
            odd[1] += not fits(prompt(S1))
            E[arm].append(S0)
            E[arm + "+"].append(S1 if fits(prompt(S1)) else S0)
    return C, Q[:m], E, five, G.titled, odd


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="evidence only")
    ap.add_argument("--data", choices=[*W.SETS, "both"], default="both")
    ap.add_argument("--n", type=int, default=0, help="first n questions, for a trial")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--rest", type=float, default=0, help="seconds of rest after every call, against heat")
    ap.add_argument("--max-temp", type=int, default=0, help="wait when the GPU reaches this temperature in C")
    ap.add_argument("--saved", action="store_true", help="use saved answers only")
    a = ap.parse_args()
    host, tag, trial = "" if a.saved else a.host, re.sub(r"[^A-Za-z0-9.]", "_", a.model), "TRIAL SIZE, NOT A RESULT: " if a.n else ""
    b, s = lambda d: P.fmt(R.boot(d)), lambda v: f"{100 * np.mean(v):.1f}"
    L = [f"# PairRepair and the title-anchored walk of arXiv 2612.36692 ({'evidence only' if a.check else a.model})", "", "Top 10 passages in every arm, same encoder, same questions. Where the prompt would be too long, the last passages are dropped."]
    log = R.TABLES / f"title_anchor_{tag}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    done = {} if a.check else P.read_log(R.TABLES / f"wide_{tag}.jsonl", lambda x: x["key"]) | P.read_log(log, lambda x: x["key"])
    t = W.template()
    for name in W.SETS if a.data == "both" else [a.data]:
        C, Q, E, five, titled, odd = evidence(name, host, a.n)
        r5 = [np.array([len(x["gold"] & set(f[i])) / len(x["gold"]) for x, f in zip(Q, five)]) for i in (0, 1)]
        gain = R.boot(r5[1] - r5[0])
        valid = gain[0] >= NEED[name] and abs(titled / TITLED[name] - 1) <= 0.05
        full = {k: np.array([x["gold"] <= set(S) for x, S in zip(Q, E[k])], float) for k in ARMS}
        L += ["", f"## {W.SETS[name]}, {len(Q)} questions", "", f"**REBUILT METHOD: {trial}{'VALID' if valid else 'NOT VALID'}**   Recall@5 dense {s(r5[0])}, walk {s(r5[1])}, gain {P.fmt(gain)} (needs at least +{NEED[name]}); names that are a title: {titled}, paper {TITLED[name]} (needs to be within 5%)", "",
              "| evidence | complete evidence | against hybrid search |", "|---|---|---|", *(f"| {v} | {s(full[k])} | {'' if k == 'hybrid' else b(full[k] - full['hybrid'])} |" for k, v in ARMS.items()),
              "", f"PairRepair on the walk: {b(full['walk+'] - full['walk'])}; hybrid + PairRepair minus walk: {b(full['hybrid+'] - full['walk'])}", f"lists shortened to fit: {odd[0]}; repairs that did not fit: {odd[1]} (of {2 * len(Q)})"]
        if a.check:
            continue
        B = {i: {k: W.prompt_of(t, C, x["q"], E[k][i]) for k in ARMS} for i, x in enumerate(Q)}
        ask = {P.key(p): (x, k, p) for i, v in B.items() for k, p in v.items() if P.key(p) not in done for x in [Q[i]["id"]]}
        print(f"{W.SETS[name]}: {len(B)} questions, calls to do {len(ask)}", flush=True)
        t0 = time.perf_counter()
        for m, (h, (qid, k, p)) in enumerate(ask.items(), 1):
            done[h] = {"key": h, "data": name, "arm": k, "qid": qid, **R.ask(host, a.model, "agent", p)}
            append(log, done[h], m == 1)
            progress(m, len(ask), t0, "call")
            if (a.rest or a.max_temp) and m < len(ask):
                cool(a.rest, a.max_temp)
        M = {fn: {k: np.array([W.best(g, R.parse_answer("agent", done[P.key(v[k])]["response"]), Q[i]["answers"]) for i, v in B.items()]) for k in ARMS} for fn, g in (("EM", R.em), ("F1", R.f1))}
        e = M["EM"]
        t1, t2 = R.boot(e["walk+"] - e["walk"]), R.boot(e["hybrid+"] - e["walk"])
        L += ["", f"| evidence | EM | F1 | EM against hybrid search ({len(B)} questions) |", "|---|---|---|---|", *(f"| {v} | {s(e[k])} | {s(M['F1'][k])} | {'' if k == 'hybrid' else b(e[k] - e['hybrid'])} |" for k, v in ARMS.items()), "",
              f"**T1. PAIRREPAIR IMPROVES THE WALK: {trial}{'NOT VALID' if not valid else W.verdict(t1)}**   EM {P.fmt(t1)} (needs at least +2.0, interval above 0)",
              f"**T2. HYBRID SEARCH + PAIRREPAIR AGAINST THE WALK: {trial}{'NOT VALID' if not valid else 'BETTER' if t2[1] > 0 else 'WORSE' if t2[2] < 0 else 'NO DIFFERENCE SHOWN'}**   EM {P.fmt(t2)}"]
    L += ["", "Rules: reports/TITLE_ANCHOR_RULES.md"]
    out = R.REPORTS / f"TITLE_ANCHOR_{'evidence' if a.check else tag}{'' if a.data == 'both' else '_' + a.data}{'_trial' if a.n else ''}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n" + "\n".join(L) + f"\n\n-> reports/{out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
