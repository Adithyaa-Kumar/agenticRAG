#!/usr/bin/env python3
"""A second published agent study with the same number of passages for plain RAG and agent, and PairRepair on both.
Rules: reports/EQUAL_PASSAGES_RULES.md, fixed before the run.   Needs once: ollama pull all-minilm
python scripts\\equal_passages.py --check       rebuild the search, evidence only, no reader model
python scripts\\equal_passages.py               answers, resumable (--rest 2 --max-temp 78 against heat, --n 5 for a trial)
python scripts\\equal_passages.py --system baseline_b       the same test on their best system"""
from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.request

import numpy as np

import pair_repair as P
import reproduce_ablation_paper as R
from wiki_answers import append, cool, progress

DATA = R.ROOT / "data" / "raw" / "agentic_rag_msc"
LOGS = "https://raw.githubusercontent.com/VishalSaravanan02/Agentic-RAG/645f69f93f524cb30b30849f87e7538514e0c63c/results/"
SYSTEMS = {"baseline_a": ("plain RAG, 5 passages", "aef4dfc1a041ab0227af1d1f50574fcb8230ad671e602c2c97cfed8fcee467f7"),
           "baseline_b": ("two fixed searches (their best system)", "6c97604cf803a4ec526815a2e702bbdc174bd5d92b42bc194cbb159a4cbcc754"),
           "ablation_1": ("agent without decomposition", "5e55a4ff14b52ca681b381f2863a15024d2767bf9105e8b149134fdead898856"),
           "main_system": ("full agent", "d1bbbd3dc00e59a739ac61f2cca8b95a882386354022b9fbf32a97d0632eaf00")}
DEV = {"validation.parquet": "https://huggingface.co/datasets/hotpotqa/hotpot_qa/resolve/main/distractor/validation-00000-of-00001.parquet",
       "hotpot_dev_distractor_v1.json": "http://curtis.ml.cmu.edu/datasets/hotpot/hotpot_dev_distractor_v1.json"}       # the same questions; the second only if the first cannot be loaded
SIZE, EMBED, BAR, TOP5 = (7405, 66581, 91350), "all-minilm", 2.0, 90.0
ARMS = {"five": "plain RAG, 5 passages", "own": "{}", "plain": "plain RAG, as many passages", "plain+": "plain RAG, as many passages + PairRepair", "own+": "{} + PairRepair"}
PROMPT = """Answer the question using only the information retrieved below. Do not use any outside knowledge. If the retrieved information is not enough, say so explicitly.

Give ONLY the short answer — a name, date, place, yes/no, or short phrase. Do not write a full sentence or explanation.

Question: {question}

Retrieved information:
{context}

Short answer:"""                                                          # word for word from their src/systems/baseline_a.py, the same in all their systems


def get(url: str, name: str):
    p = DATA / name
    if not p.exists():
        DATA.mkdir(parents=True, exist_ok=True)
        print(f"downloading {name} ...", flush=True)
        part = p.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=120) as r, part.open("wb") as f:
            while b := r.read(1 << 20):
                f.write(b)
        part.replace(p)
    return p


def logs() -> dict[str, dict]:
    out = {}
    for s, (_, sha) in SYSTEMS.items():
        p = get(LOGS + f"{s}_eval.jsonl", f"{s}_eval.jsonl")
        if R.sha(p) != sha:
            raise SystemExit(f"[FAIL] hash mismatch for {p}; delete that file and rerun")
        with p.open(encoding="utf-8") as f:
            out[s] = {x["question_id"]: x for x in map(json.loads, f)}
    return out


def questions() -> tuple[int, dict[str, str], dict[str, set[str]]]:
    """-> number of questions, article -> text, question -> titles of its gold articles"""
    err = []
    for name, url in DEV.items():
        try:
            p = get(url, name)
        except OSError as e:
            err.append(f"{name}: {e!r}")
            continue
        if p.suffix == ".parquet":
            import pandas as pd
            d = pd.read_parquet(p, columns=["id", "context", "supporting_facts"])
            rows = ((i, list(zip(c["title"], c["sentences"])), c2["title"]) for i, c, c2 in zip(d["id"], d["context"], d["supporting_facts"]))
        else:
            rows = ((x["_id"], x["context"], [t for t, _ in x["supporting_facts"]]) for x in json.loads(p.read_text(encoding="utf-8")))
        art, gold = {}, {}
        for i, ctx, g in rows:
            gold[i] = {str(t) for t in g}
            for t, s in ctx:
                art.setdefault(str(t), " ".join(x.strip() for x in s))
        return len(gold), art, gold
    raise SystemExit("[FAIL] could not download the HotpotQA validation questions:\n" + "\n".join(err))


def cut(text: str) -> list[str]:
    """100 words, 20 words of overlap"""
    w, out, a = text.split(), [], 0
    while a < len(w):
        out.append(" ".join(w[a: a + 100]))
        if a + 100 >= len(w):
            break
        a += 80
    return out


def embed(host: str, texts: list[str], rest: float, limit: int) -> np.ndarray:
    def call(x):
        body = json.dumps({"model": EMBED, "input": x, "truncate": True}).encode()
        with urllib.request.urlopen(urllib.request.Request(host + "/api/embed", body, {"Content-Type": "application/json"}), timeout=600) as r:
            return json.loads(r.read())["embeddings"]
    out, short = [], 0
    for i in range(0, len(texts), 64):
        x = texts[i: i + 64]
        try:
            out += call(x)
        except urllib.error.HTTPError as e:
            if e.code != 400:
                raise SystemExit(f"[FAIL] Ollama could not embed: {e.read().decode(errors='replace')[:200]}\nRun: ollama pull {EMBED}") from None
            for t in x:                                                    # some Ollama versions refuse a long text instead of cutting it
                w = t.split()
                while True:
                    try:
                        out += call([" ".join(w)])
                        break
                    except urllib.error.HTTPError:
                        if len(w) < 20:
                            raise
                        w = w[: int(0.9 * len(w))]
                short += len(w) < len(t.split())
        if i and i % 9600 == 0:
            print(f"  embedded {i}/{len(texts)}", flush=True)
            cool(rest, limit)
    if short:
        print(f"  {short} texts were shortened by us because Ollama refused them", flush=True)
    v = np.array(out, np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def held(row: dict, at: dict[str, int]) -> list[int]:
    """the different passages a system gave its reader, in its order"""
    return list(dict.fromkeys(at[d] for hop in row["docs_retrieved_per_hop"] for d in hop))


def repair(C: P.Corpus, q: str, S: list[int]) -> list[int]:
    """PairRepair with an exchange only: the last passage that is not the partner leaves, the size stays"""
    for j, i in P.pick("gap", C, q, S):
        d = max(k for k in range(len(S)) if S[k] != i)
        S = [*S[:d], *S[d + 1:], j]
    return S


def calls(s: str, row: dict) -> int:
    """model calls of their system for one question, from its code"""
    return {"baseline_a": 1, "baseline_b": 2}.get(s) or (2 if row["hop_necessity_classification"] == "NO" else 2 + (s == "main_system") + row["num_hops"])


def gain_word(t: tuple) -> str:
    real, small = t[1] > 0, t[2] < BAR
    return "REAL BUT SMALL" if real and small else "REAL GAIN" if real else "EXPLAINED BY THE NUMBER OF PASSAGES" if small else "UNDECIDED"


def side(t: tuple) -> str:
    return "BETTER" if t[1] > 0 else "WORSE" if t[2] < 0 else "NO DIFFERENCE SHOWN"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="evidence only")
    ap.add_argument("--system", choices=("main_system", "baseline_b"), default="main_system")
    ap.add_argument("--n", type=int, default=0, help="first n questions, for a trial")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--rest", type=float, default=0, help="seconds of rest after every call, against heat")
    ap.add_argument("--max-temp", type=int, default=0, help="wait when the GPU reaches this temperature in C")
    ap.add_argument("--saved", action="store_true", help="use saved answers only")
    a = ap.parse_args()
    host, tag, trial = "" if a.saved else a.host, re.sub(r"[^A-Za-z0-9.]", "_", a.model), "TRIAL SIZE, NOT A RESULT: " if a.n else ""
    b, s = lambda d: P.fmt(R.boot(d)), lambda v: f"{100 * np.mean(v):.1f}"
    log = logs()
    count, art, gold = questions()
    names = [(f"{t}_{k}", t, x) for t, text in art.items() for k, x in enumerate(cut(text))]
    at = {n: i for i, (n, _, _) in enumerate(names)}
    size = (count, len(art), len(names))
    ids = sorted(log["baseline_a"])[: a.n or None]
    lost = {d for r in log.values() for x in r.values() for h in x["docs_retrieved_per_hop"] for d in h} - at.keys()
    print(f"questions, articles, pieces: {size}, expected {SIZE}; saved passages that do not exist here: {len(lost)}", flush=True)
    if size != SIZE or lost:
        raise SystemExit("[FAIL] NOT VALID: this is not the collection of that study. Send me this output.")
    f = DATA / "all-minilm.npz"
    if not f.exists():
        if not host:
            raise SystemExit(f"[FAIL] {f.name} is missing; run without --saved while Ollama is running")
        print(f"embedding {len(names)} pieces, a few minutes ...", flush=True)
        every = sorted(log["baseline_a"])
        np.savez(f, docs=embed(host, [x for _, _, x in names], a.rest, a.max_temp), qs=embed(host, [log["baseline_a"][q]["question"] for q in every], 0, 0), ids=np.array(every))
    z = np.load(f)
    docs, qs = z["docs"], dict(zip(z["ids"].tolist(), z["qs"]))
    print("building the link index, a minute or two ...", flush=True)
    C = P.Corpus([(t, x) for _, t, x in names])
    E, hit = {}, []
    for q in ids:
        text = log["baseline_a"][q]["question"]
        five = held(log["baseline_a"][q], at)
        rank = [int(i) for i in np.argsort(-(docs @ qs[q]), kind="stable")[:40]]
        hit.append(len(set(rank[:5]) & set(five)) / 5)
        long = [*five, *(i for i in rank if i not in five)]
        for y in SYSTEMS:
            own = held(log[y][q], at)
            plain = long[: len(own)]
            E[y, q] = {"five": five, "own": own, "plain": plain, "plain+": repair(C, text, plain), "own+": repair(C, text, own)}
            if len({len(v) for k, v in E[y, q].items() if k != "five"}) != 1:
                raise SystemExit("[FAIL] the arms do not have the same size")
    same5 = 100 * np.mean(hit)
    full = {(y, k): np.array([gold[q] <= {C.title[i] for i in E[y, q][k]} for q in ids], float) for y in SYSTEMS for k in ARMS}
    L = [f"# Second agent study, same number of passages ({'evidence only' if a.check else a.model + ', ' + SYSTEMS[a.system][0]})", "", f"{len(ids)} questions. Our search finds {same5:.1f}% of their saved top 5 (needs {TOP5:.0f}%): {'ok' if same5 >= TOP5 else 'NOT VALID'}", "",
         "## Complete evidence, percent of questions", "", "| their system | model calls | passages | complete | plain RAG, same number | system minus plain | plain + PairRepair | against plain | against the system | system + PairRepair |", "|---|---|---|---|---|---|---|---|---|---|"]
    for y, (label, _) in SYSTEMS.items():
        g = lambda k: full[y, k]
        L.append(f"| {label} | {np.mean([calls(y, log[y][q]) for q in ids]):.1f} | {np.mean([len(E[y, q]['own']) for q in ids]):.1f} | {s(g('own'))} | {s(g('plain'))} | {b(g('own') - g('plain')) if y != 'baseline_a' else ''} | {s(g('plain+'))} | {b(g('plain+') - g('plain'))} | {b(g('plain+') - g('own'))} | {s(g('own+'))} |")
    L += ["", "Plain RAG makes 1 model call and PairRepair adds none."]
    if not a.check:
        y, label = a.system, SYSTEMS[a.system][0]
        ask_for = {(q, k): PROMPT.format(question=log[y][q]["question"], context="\n\n".join(f"[{C.title[i]}] {C.text[i]}" for i in E[y, q][k])) for q in ids for k in ARMS}
        keep = [q for q in ids if all(len(ask_for[q, k]) / 3.5 <= P.MAX_TOK for k in ARMS)]                      # left out of every arm otherwise
        out = R.TABLES / f"equal_passages_{tag}.jsonl"
        out.parent.mkdir(parents=True, exist_ok=True)
        done = P.read_log(out, lambda x: x["key"])
        todo = {P.key(ask_for[q, k]): (q, k) for q in keep for k in ARMS if P.key(ask_for[q, k]) not in done}
        print(f"{len(keep)} questions, {len(ids) - len(keep)} too long, calls to do {len(todo)}", flush=True)
        t0 = time.perf_counter()
        for m, (h, (q, k)) in enumerate(todo.items(), 1):
            done[h] = {"key": h, "system": y, "arm": k, "qid": q, **R.ask(host, a.model, "text", ask_for[q, k])}
            append(out, done[h], m == 1)
            progress(m, len(todo), t0, "call")
            if (a.rest or a.max_temp) and m < len(todo):
                cool(a.rest, a.max_temp)
        M = {name: {k: np.array([fn(done[P.key(ask_for[q, k])]["response"].strip(), log[y][q]["gold_answer"]) for q in keep]) for k in ARMS} for name, fn in (("EM", R.em), ("F1", R.f1))}
        e = M["EM"]
        theirs = R.boot([R.em(log[y][q]["final_answer"], log[y][q]["gold_answer"]) - R.em(log["baseline_a"][q]["final_answer"], log[y][q]["gold_answer"]) for q in keep])
        first, v1, v2, v3 = (R.boot(e[i] - e[j]) for i, j in (("own", "five"), ("own", "plain"), ("plain+", "plain"), ("plain+", "own")))
        bad = "NOT VALID (search)" if same5 < TOP5 else "NOT VALID (no gain to explain)" if first[1] <= 0 else ""
        L += ["", f"## Answers, {len(keep)} questions", "", "| evidence | EM | F1 | EM against 5 passages |", "|---|---|---|---|", *(f"| {v.format(label)} | {s(e[k])} | {s(M['F1'][k])} | {'' if k == 'five' else b(e[k] - e['five'])} |" for k, v in ARMS.items()),
              "", f"gain as published, their model: {P.fmt(theirs)}; the same comparison with our reader: {P.fmt(first)}", "",
              f"**V1. {label.upper()} AGAINST PLAIN RAG WITH AS MANY PASSAGES: {trial}{bad or gain_word(v1)}**   EM {P.fmt(v1)}",
              f"**V2. PAIRREPAIR ON PLAIN RAG: {trial}{'NOT VALID (search)' if same5 < TOP5 else 'PASS' if v2[0] >= BAR and v2[1] > 0 else 'FAIL'}**   EM {P.fmt(v2)} (needs at least +{BAR}, interval above 0)",
              f"**V3. PLAIN RAG + PAIRREPAIR AGAINST {label.upper()}: {trial}{'NOT VALID (search)' if same5 < TOP5 else side(v3)}**   EM {P.fmt(v3)}",
              f"PairRepair on their system: {b(e['own+'] - e['own'])}",
              f"their system + PairRepair against plain RAG + PairRepair (added after the first run, no verdict): {b(e['own+'] - e['plain+'])}"]
    L += ["", "Rules: reports/EQUAL_PASSAGES_RULES.md"]
    p = R.REPORTS / f"EQUAL_PASSAGES_{'evidence' if a.check else a.system + '_' + tag}{'_trial' if a.n else ''}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n" + "\n".join(L) + f"\n\n-> reports/{p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
