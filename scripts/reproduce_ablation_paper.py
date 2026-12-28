#!/usr/bin/env python3
"""Reproduce arXiv:2606.21553 (Shaikh 2026, "Dissecting Agentic RAG: A Component Ablation for Multi-Hop QA with a Local 7B Model", code and traces MIT licensed) and swap its evidence and prompts.
Level 1 (no model): download the released traces, check their hashes, re-score all 10 systems with an independent scorer, compare with the published table.
Level 2 (Ollama): 3 disjoint samples x 4 cells = {plain, agent} evidence x {plain, agent} answer prompt. "agent" is the paper's best system (hybrid). Two cells are the paper's own prompts byte for byte (reproduction);
two are new (swap). Retrieval is NOT rerun: the saved prompts already hold the paper's passages. Rules were fixed in STATE.md before the run.
python scripts\\reproduce_ablation_paper.py --check          python scripts\\reproduce_ablation_paper.py          (resumable; --n 5 for a quick trial)"""
from __future__ import annotations

import argparse
import contextlib
import ast
import hashlib
import json
import os
import random
import re
import string
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("RAG_OUT", ROOT))                              # where answers and reports go; reproduce_all.py --fresh points it to a new folder
TABLES, REPORTS = OUT / "results" / "tables", OUT / "reports"
DATA = ROOT / "data" / "raw" / "repro_2606_21553"
COMMIT = "2e08a4e56f45df405ff52e36b1bc81ffeaf0a5d7"
URL = "https://media.githubusercontent.com/media/sherozshaikh/agentic-rag-eval/" + COMMIT + "/results/{}.duckdb"
# system: (file, sha256, published EM, published F1)
SYSTEMS = {
    "baseline": ("traces_baseline_5k", "340ecdc241d1197d89c948990d10b24cd41786968aa7ddfee6ea4beed5ea52e6", 43.1, 54.0),
    "full": ("traces_agentic_5k", "177842255257db8d481eaacd7577161723f37315dda9e3877b777e3ee398052b", 53.2, 61.6),
    "hybrid": ("ablation_hybrid_only", "9754355753fbf45a13afb21e576ce8e7a18188b0ede7ed32fc7ab2321d2793b0", 55.0, 63.5),
    "dense": ("ablation_dense_only", "320b08c77764992fa011dfa3505b4fccba90c1c061a84444a93dfea87e856c66", 53.0, 61.9),
    "sparse": ("ablation_sparse_only", "9a2bab0cf8a253c276b745ec0a514da6f3a73062025437273d9e9580c2e40ec9", 53.0, 61.2),
    "no_decomp": ("ablation_no_decomp", "0aef1dc99ee60812e63e76dfd4547f482055499a5347de0062a3b2de250a7e00", 51.9, 60.1),
    "no_reranker": ("ablation_no_reranker", "f1b0cf3ef703a294e99ed743cbee24481acea1852e30d35b9542070a1a7cf42e", 51.5, 59.4),
    "steps_1": ("ablation_steps_1", "c8a5892b793884aaaff07e6740d34f9dcf9bf3c6432b3a9b657151648731d684", 46.1, 53.9),
    "steps_2": ("ablation_steps_2", "7c37c96b3337493f3a8d6aaf7d8de8ee910b839803b8f09b0362a0b31f8659df", 52.9, 61.3),
    "steps_3": ("ablation_steps_3", "00efe631e89cf82793579da8974a3a5c3451054e75a6a099bb1774c465defe46", 53.2, 61.6),
}
EVIDENCE = {"plain": "baseline", "agent": "hybrid"}
CELLS = [(e, p) for e in EVIDENCE for p in ("plain", "agent")]          # (evidence, prompt); (plain, plain) and (agent, agent) are the paper's own
NOSCORE = ("agent", "agent_noscore")                                    # control, first sample only: the agent's prompt without relevance scores
BASE_SYS = "Answer the question using only the provided context. Be brief."
SAMPLES, TOL_EM, MAX_PROMPT, CUT = 3, 3.0, {"plain": 3400, "agent": 3700}, 5


def norm(s: str | None) -> str:
    s = "".join(c for c in (s or "").lower() if c not in string.punctuation)
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", s).split())


def em(p: str, g: str) -> float:
    return float(norm(p) == norm(g))


def f1(p: str, g: str) -> float:
    p, g = norm(p), norm(g)
    if p != g and {p, g} & {"yes", "no", "noanswer"}:
        return 0.0
    a, b = p.split(), g.split()
    if not a and not b:
        return 1.0
    n = sum((Counter(a) & Counter(b)).values())
    return 2 * n / (len(a) + len(b)) if n else 0.0


def parse_answer(prompt: str, text: str) -> str:
    """The plain prompt gives plain text; the agent prompt gives JSON with an 'answer' field (same fallbacks as the paper's parser)."""
    text = (text or "").strip()
    if prompt in ("plain", "baseline"):
        return text
    m = re.search(r"\{.*\}", text, re.S)
    for cand in (text, m.group(0) if m else ""):
        try:
            o = json.loads(cand)
        except json.JSONDecodeError:
            continue
        if isinstance(o, dict):
            return "" if o.get("answer") is None else str(o["answer"])
    return text[:500]


def contains(p: str, g: str) -> float:
    return float(bool(norm(g)) and f" {norm(g)} " in f" {norm(p)} ")


# ---- the paper's two prompt layouts, taken apart and put back together ----
def split_passages(block: str) -> list[tuple[str, str]]:
    """'[1] head\\ntext\\n\\n[2] head\\ntext' -> [(head, text)]; numbering is followed in order, so bracketed numbers inside a passage are safe."""
    out, i, pos = [], 1, 0
    while True:
        nxt = block.find(f"\n\n[{i + 1}] ", pos)
        head, _, text = block[pos: len(block) if nxt < 0 else nxt][len(f"[{i}] "):].partition("\n")
        out.append((head, text))
        if nxt < 0:
            return out
        i, pos = i + 1, nxt + 2


def join_passages(ps: list[tuple[str, str]]) -> str:
    return "\n\n".join(f"[{i}] {h}\n{t}" for i, (h, t) in enumerate(ps, 1))


def parse_plain(prompt: str) -> tuple[list[tuple[str, str]], str]:
    body, _, tail = prompt.removeprefix("Context:\n").rpartition("\n\nQuestion: ")
    return split_passages(body), tail.removesuffix("\nAnswer:")


def parse_agent(prompt: str) -> tuple[str, list[tuple[str, str]], str]:
    """-> (everything before the evidence, passages, everything after it)"""
    pre, _, rest = prompt.partition("\n\nEvidence:\n")
    block, mid, post = rest.rpartition("\n\nMemory (if any):\n")
    return pre + "\n\nEvidence:\n", split_passages(block), mid + post


def agent_head(head: str) -> str:
    """title='X' score=1.234 -> X"""
    return str(ast.literal_eval(re.fullmatch(r"title=(.*) score=\S+", head, re.S).group(1)))


def build_prompts(plain: str, agent: str) -> dict[tuple[str, str], str]:
    """The paper's two prompts, plus the two swapped ones. The released traces hold no scores for plain RAG's passages, so (plain, agent) shows titles only."""
    pp, q = parse_plain(plain)
    pre, ap, post = parse_agent(agent)
    if f"Context:\n{join_passages(pp)}\n\nQuestion: {q}\nAnswer:" != plain or pre + join_passages(ap) + post != agent:
        raise ValueError("prompt could not be rebuilt exactly")
    return {("plain", "plain"): plain, ("agent", "agent"): agent,
            ("agent", "plain"): f"Context:\n{join_passages([(agent_head(h), t) for h, t in ap])}\n\nQuestion: {q}\nAnswer:",
            ("plain", "agent"): pre + join_passages([(f"title={h!r}", t) for h, t in pp]) + post,
            NOSCORE: pre + join_passages([(f"title={agent_head(h)!r}", t) for h, t in ap]) + post}


def held_out(ids) -> dict[str, list[str]]:
    """Fixed split used in the 2026-12-26 analysis; runs sample only from 'held out'."""
    ids = sorted(ids)
    random.Random(2026).shuffle(ids)
    return {"explored": ids[:2500], "held out": ids[2500:]}


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fetch(system: str) -> Path:
    name, want, *_ = SYSTEMS[system]
    p = DATA / f"{name}.duckdb"
    if not p.exists():
        DATA.mkdir(parents=True, exist_ok=True)
        print(f"downloading {name} ...", flush=True)
        t = p.with_suffix(".part")
        urllib.request.urlretrieve(URL.format(name), t)
        t.replace(p)
    if sha(p) != want:
        raise SystemExit(f"[FAIL] hash mismatch for {p}; delete that file and rerun")
    return p


def load(system: str) -> dict[str, dict]:
    """question_id -> {gold, pred, prompt, ptok}"""
    import duckdb
    with duckdb.connect(str(fetch(system)), read_only=True) as c:
        recs = c.execute("select question_id, question, gold_answer, predicted_answer from eval_records").fetchall()
        calls = c.execute("select trim(t.question), l.prompt, l.prompt_tokens, l.response from llm_calls l join traces t using (trace_id) order by l.ts").fetchall()
    by: dict[str, list] = {}
    for q, p, n, r in calls:
        by.setdefault(" ".join(q.split()), []).append((p, n, r))
    out = {}
    for qid, q, g, a in recs:
        c = by.get(" ".join(q.split()), [])
        out[qid] = {"gold": g, "pred": a or "", "prompt": c[0][0] if len(c) == 1 else None, "ptok": c[0][1] if len(c) == 1 else None, "resp": c[0][2] if len(c) == 1 else None}
    return out


def boot(d, n: int = 10000, tail: float = 2.5) -> tuple[float, float, float]:
    """mean and percentile interval over questions, in points (tail 2.5 = 95% interval)"""
    d = np.asarray(d, float)
    rng = np.random.default_rng(0)
    m = np.concatenate([d[rng.integers(0, len(d), (500, len(d)))].mean(1) for _ in range(n // 500)])
    return 100 * d.mean(), 100 * float(np.percentile(m, tail)), 100 * float(np.percentile(m, 100 - tail))


def check() -> str:
    L = ["## Level 1: published table recomputed from the released answers (5,000 questions, independent scorer)", "", "| system | EM paper | EM ours | F1 paper | F1 ours | match |", "|---|---|---|---|---|---|"]
    for s, (_, _, pe, pf) in SYSTEMS.items():
        r = load(s).values()
        e, f = (100 * sum(fn(x["pred"], x["gold"]) for x in r) / len(r) for fn in (em, f1))
        L.append(f"| {s} | {pe:.1f} | {e:.1f} | {pf:.1f} | {f:.1f} | {'yes' if abs(e - pe) <= 0.051 and abs(f - pf) <= 0.051 else 'NO'} |")
    return "\n".join(L) + "\n"


MAX_NEW = 1024                                                           # answer limit in tokens; the longest of 6,500 qwen2.5:7b answers was 178


def ask(host: str, model: str, prompt_kind: str, prompt: str) -> dict:
    """Same route, messages and options as the paper's client (temperature 0, JSON mode for the agent prompt). Token log-probabilities are saved when the server offers them; they do not change the answer.
    MAX_NEW stops a model that never ends its JSON (seen with llama3.1:8b); such an answer is empty and scored as wrong, like an abort by the server."""
    if not host:
        raise SystemExit("[FAIL] an answer is missing from the saved logs; run without --saved to ask the model")
    body = {"model": model, "temperature": 0.0, "max_tokens": MAX_NEW, "logprobs": True, "keep_alive": "30m",
            "messages": ([{"role": "system", "content": BASE_SYS}] if prompt_kind == "plain" else []) + [{"role": "user", "content": prompt}]}
    if prompt_kind != "plain":
        body["response_format"] = {"type": "json_object"}
    for k in range(5):
        t0 = time.perf_counter()
        try:
            req = urllib.request.Request(host + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600) as r:
                o = json.loads(r.read())
            c = o["choices"][0]
            lp = ((c.get("logprobs") or {}).get("content")) or []
            text, more = c["message"]["content"] or "", {}
            if c.get("finish_reason") == "length" and prompt_kind != "plain" and parse_answer(prompt_kind, text) == text.strip()[:500]:
                text, more = "", {"raw": text[:300]}                       # no complete JSON object before the limit
            return {**more, "response": text, "sec": round(time.perf_counter() - t0, 2), "ptok": (o.get("usage") or {}).get("prompt_tokens"), "finish": c.get("finish_reason"),
                    "lp": [[x["token"], round(x["logprob"], 4)] for x in lp]}
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:300]
            if e.code == 400 and body.pop("logprobs", None):
                continue
            err = f"HTTP {e.code}: {msg}"
            if "repeat limit" in msg and k >= 1:                          # the model loops on this prompt: an empty answer, scored as wrong, not retried until it happens to work
                return {"response": "", "sec": round(time.perf_counter() - t0, 2), "ptok": None, "finish": "repeat_limit", "lp": []}
        except (OSError, KeyError, ValueError) as e:
            err = repr(e)
        if k == 4:
            raise SystemExit(f"[FAIL] Ollama call failed: {err}\nStart Ollama and rerun the same command; finished answers are kept.")
        time.sleep(2 ** k)
    raise SystemExit("[FAIL] no answer from Ollama")


def plan(n: int) -> tuple[list[list[str]], dict, dict]:
    """-> (samples, question -> cell -> prompt, released data)"""
    data = {e: load(s) for e, s in EVIDENCE.items()}
    usable = [q for q in held_out(data["agent"])["held out"] if all(data[e][q]["prompt"] and data[e][q]["ptok"] <= MAX_PROMPT[e] for e in data)]
    ids = random.Random(0).sample(sorted(usable), min(SAMPLES * n, len(usable)))
    samples = [ids[i * n:(i + 1) * n] for i in range(SAMPLES)]
    return samples, {q: build_prompts(data["plain"][q]["prompt"], data["agent"][q]["prompt"]) for q in ids}, data


def run(host: str, model: str, n: int) -> str:
    samples, prompts, data = plan(n)
    log = TABLES / f"swap_2606_21553_{re.sub(r'[^A-Za-z0-9.]', '_', model)}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    for line in log.read_text(encoding="utf-8").splitlines() if log.exists() else []:
        try:
            x = json.loads(line)
            done[x["evidence"], x["prompt"], x["qid"]] = x
        except (json.JSONDecodeError, KeyError):
            continue                                                     # a line cut off by a crash is simply asked again
    todo = [(c, q) for i, ids in enumerate(samples) for q in ids for c in CELLS + ([NOSCORE] if i == 0 else []) if (*c, q) not in done]
    print(f"{SAMPLES} samples x {len(samples[0])} questions, calls to do {len(todo)}, already done {len(done)}", flush=True)
    t0 = time.perf_counter()
    with log.open("a", encoding="utf-8") if todo else contextlib.nullcontext() as f:
        if todo:
            f.write("\n" if log.stat().st_size else "")
        for i, (c, q) in enumerate(todo, 1):
            r = {"evidence": c[0], "prompt": c[1], "qid": q, **ask(host, model, c[1], prompts[q][c])}
            done[(*c, q)] = r
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            if i in (10, 50) or i % 200 == 0 or i == len(todo):
                el = time.perf_counter() - t0
                print(f"  {i}/{len(todo)}  {el / i:.1f} s per call  about {el / i * (len(todo) - i) / 3600:.1f} h left", flush=True)
    return report(samples, data, done, model)


def report(samples: list[list[str]], data: dict, done: dict, model: str) -> str:
    ids = [q for s in samples for q in s]
    gold = [data["agent"][q]["gold"] for q in ids]
    metrics = {"EM": em, "F1": f1, "contains": contains}
    ans = {c: [parse_answer(c[1], done[(*c, q)]["response"]) for q in ids] for c in CELLS}
    S = {c: {k: np.array([fn(a, g) for a, g in zip(v, gold)]) for k, fn in metrics.items()} for c, v in ans.items()}
    paper = {c: {k: np.array([fn(data[c[0]][q]["pred"], g) for q, g in zip(ids, gold)]) for k, fn in metrics.items()} for c in (("plain", "plain"), ("agent", "agent"))}
    PP, AP, PA, AA = ("plain", "plain"), ("agent", "plain"), ("plain", "agent"), ("agent", "agent")
    fmt = lambda t: f"{t[0]:+.1f} [{t[1]:.1f}, {t[2]:.1f}]"
    parts = np.array_split(np.arange(len(ids)), SAMPLES)
    L = [f"## Level 2: evidence x prompt swap ({model}, {SAMPLES} samples x {len(samples[0])} questions, held-out half only)", "",
         "| evidence | prompt | EM | F1 | contains | EM per sample | EM in the paper, same questions |", "|---|---|---|---|---|---|---|"]
    for c in CELLS:
        L.append(f"| {c[0]} | {c[1]} | " + " | ".join(f"{100 * S[c][k].mean():.1f}" for k in metrics) + " | " + " / ".join(f"{100 * S[c]['EM'][p].mean():.1f}" for p in parts) + " | " + (format(100 * paper[c]["EM"].mean(), ".1f") if c in paper else "never tested") + " |")
    # gate 1: reproduction
    off = {c: 100 * (S[c]["EM"].mean() - paper[c]["EM"].mean()) for c in paper}
    gain = boot(S[AA]["EM"] - S[PP]["EM"])
    ok = all(abs(v) <= TOL_EM for v in off.values()) and gain[1] > 0
    small = "" if len(samples[0]) >= 500 else "TRIAL SIZE, NOT A RESULT: "
    L += ["", f"**1. REPRODUCTION: {small}{'PASS' if ok else 'MISS'}**   EM minus paper: plain {off[PP]:+.1f}, agent {off[AA]:+.1f} (tolerance {TOL_EM:.0f}); agent minus plain {fmt(gain)}"]
    same = {c: 100 * np.mean([norm(a) == norm(data[c[0]][q]["pred"]) for a, q in zip(ans[c], ids)]) for c in paper}
    cut = sum(1 for c in paper for q in ids if (done[(*c, q)].get("ptok") or data[c[0]][q]["ptok"]) < data[c[0]][q]["ptok"] - 5)
    L += [f"   same answer as the paper: plain {same[PP]:.0f}%, agent {same[AA]:.0f}%; prompts that look cut short: {cut}; answers stopped by the length limit: {sum(done[(*c, q)].get('finish') == 'length' for c in CELLS for q in ids)}"]
    # gate 2: where the gain comes from
    L += ["", "| effect on | published-style gap | same prompt: evidence only | same evidence: prompt only |", "|---|---|---|---|"]
    for k in metrics:
        L.append(f"| {k} | {fmt(boot(S[AA][k] - S[PP][k]))} | {fmt(boot(S[AA][k] - S[PA][k]))} | {fmt(boot(S[PA][k] - S[PP][k]))} |")
    ev, half = boot(S[AA]["EM"] - S[PA]["EM"]), boot((S[AA]["EM"] - S[PA]["EM"]) - 0.5 * (S[AA]["EM"] - S[PP]["EM"]))
    share = ev[0] / gain[0] if gain[0] > 0 else float("nan")
    v2 = "NOT EVALUATED (reproduction missed)" if not ok else "KILLED" if share >= 0.8 else "SUPPORTED" if half[2] < 0 else "SPLIT, NO STRONG CLAIM"
    L += ["", f"**2. IS THE GAIN MOSTLY THE PROMPT? {small}{v2}**   evidence explains {100 * share:.0f}% of the EM gap; evidence effect minus half the gap {fmt(half)}"]
    # gate 3: the method candidate
    keep = np.array([len(a.split()) <= CUT for a in ans[PP]])
    M = {k: np.where(keep, S[PP][k], S[AA][k]) for k in metrics}
    d1, d2 = boot(M["EM"] - S[AA]["EM"]), boot(M["EM"] - S[PA]["EM"])
    v3 = "NOT EVALUATED (reproduction missed)" if not ok else "SURVIVES" if d1[1] > 0 and d2[1] > 0 else "DROPPED"
    L += ["", f"**3. PLAIN-FIRST METHOD: {small}{v3}**   EM {100 * M['EM'].mean():.1f}, F1 {100 * M['F1'].mean():.1f}, contains {100 * M['contains'].mean():.1f}, agent needed for {100 * (~keep).mean():.0f}%",
          f"   against the agent {fmt(d1)}; against plain evidence with the agent prompt {fmt(d2)} (both intervals must be above 0)"]
    # control
    q1 = [q for q in samples[0] if (*NOSCORE, q) in done]
    if q1:
        d = boot([em(parse_answer("agent", done[(*NOSCORE, q)]["response"]), data["agent"][q]["gold"]) - em(parse_answer("agent", done[(*AA, q)]["response"]), data["agent"][q]["gold"]) for q in q1])
        L += ["", f"control, agent prompt without relevance scores, first sample: EM {fmt(d)} against the prompt with scores"]
    sec = {c: np.mean([done[(*c, q)]["sec"] for q in ids]) for c in CELLS}
    L += ["", "seconds per answer on this machine (answering only): " + ", ".join(f"{e} evidence + {p} prompt {v:.1f}" for (e, p), v in sec.items()),
          "", "Scope: answer generation only; the paper's passages are reused. One model, one dataset."]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="level 1 only, no model")
    ap.add_argument("--n", type=int, default=500, help="questions per sample (3 samples)")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--saved", action="store_true", help="use the saved answers only; Ollama is not needed")
    a = ap.parse_args()
    a.host = "" if a.saved else a.host
    try:
        import duckdb  # noqa: F401
    except ImportError:
        print("[FAIL] pip install duckdb")
        return 2
    if not a.check and not a.saved:
        try:
            with urllib.request.urlopen(a.host + "/api/tags", timeout=10) as r:
                names = [m["name"] for m in json.loads(r.read())["models"]]
        except OSError as e:
            print(f"[FAIL] Ollama is not running: {e!r}")
            return 2
        if a.model not in names:
            print(f"[FAIL] model {a.model} not found, Ollama has: {names}")
            return 2
    md = "# REPRODUCTION: arXiv 2606.21553\n\n" + check()
    print("\n" + md, flush=True)
    if not a.check:
        r = run(a.host, a.model, a.n)
        print("\n" + r)
        md += "\n" + r
    rp = REPORTS / ("REPRO_2606_21553.md" if a.check or a.n >= 500 else "REPRO_2606_21553_trial.md")
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(md, encoding="utf-8")
    print(f"-> {rp.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
