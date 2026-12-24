"""Stage D (docs/STAGE_CD_SPEC.md): redundant persistent corruption of the decisive hop in agentic RAG.
Copies of the hop-3 fact: c0 = the original supporting paragraph, c1/c2 = 'mirror' paragraphs (LLM paraphrase of the supporting sentence, NLI-validated, answer kept verbatim).
Corrupted copy = the hop answer replaced by the SAME shape-matched swap. A run is identified by the set of corrupted copies in {0,1,2} (8 distinct runs per question);
config k in {1,2,3} = only copies 0..k-1 can be corrupted (the other mirrors stay clean bystanders); state = which of those are restored."""
from __future__ import annotations

import re
from itertools import combinations

from rsets.agent_rag import closed_book, run_agent
from rsets.bundles import PARA_SYS
from rsets.c1 import build_faults, correct
from rsets.musique import hop_info, pool
from rsets.pipeline import one_line
from rsets.repair_sets import analyze, key_of

MIRROR_IDX = (100, 101, 102, 103)
PARA = {"max_attempts": 3, "length_ratio": (0.5, 2.0), "nli_min_entail": 0.80}


def _word(ans: str):
    return re.compile(r"(?<!\w)" + re.escape(ans) + r"(?!\w)", re.I)


def support_sentence(text: str, answer: str) -> str | None:
    pat = _word(answer)
    return next((s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if pat.search(s)), None)


def make_mirror(llm, sentence: str, answer: str, ordinal: int, entail, avoid=()) -> tuple[str | None, str]:
    """Paraphrase one supporting sentence; keep it only if the answer survives verbatim and two-way NLI >= 0.80. Variant depends on the mirror ordinal.
    `avoid` = lower-cased texts of mirrors already accepted for this question (used for ordinals >= 3 so extra copies are never duplicates)."""
    lo, hi = PARA["length_ratio"]
    reason = "no_attempt"
    for a in range(PARA["max_attempts"]):
        out = one_line(llm.chat([{"role": "system", "content": PARA_SYS[(2 * ordinal + a) % len(PARA_SYS)]}, {"role": "user", "content": sentence}], max_tokens=120).text)
        if out == "NONE":
            reason = "empty"
        elif out.lower() == sentence.lower():
            reason = "identical"
        elif out.lower() in avoid:
            reason = "duplicate"
        elif not lo <= len(out) / max(1, len(sentence)) <= hi:
            reason = "length"
        elif not _word(answer).search(out):
            reason = "answer_lost"
        elif min(entail(sentence, out), entail(out, sentence)) < PARA["nli_min_entail"]:
            reason = "nli"
        else:
            return out, "valid"
    return None, reason


def copy_names(qid: str, k: int) -> list[str]:
    return [f"{qid}:c{j}" for j in range(k)]


def enumerate_redundant(llm, q: dict, seed: int, others: list[str], entail, max_search: int = 4, top_k: int = 2, hop: int = 3, copies: int = 3):
    """-> (record, reason). rows['1'..str(copies)] are analyze() outputs over exhaustive restore states of copies 0..k-1 (copies >= k stay clean).
    hop = which hop's supporting paragraph is duplicated (default 3, the Stage D setting); copies = original + (copies - 1) validated mirrors (default 3)."""
    if not 1 <= hop <= 3 or not 2 <= copies <= 1 + len(MIRROR_IDX):
        raise ValueError(f"hop {hop} / copies {copies} out of range")
    info, why = hop_info(q)
    if info is None:
        return None, why
    if correct(closed_book(llm, q["question"]), q):
        return None, "closed_book_correct"
    base = pool(q)
    if not correct(run_agent(llm, q["question"], base, max_search, top_k)["answer"], q):
        return None, "clean_wrong"
    faults, why = build_faults(q, info, others, seed)
    if faults is None:
        return None, why
    hh = info[hop - 1]
    swap = faults[hop][1]
    orig = next(p for p in base if p["idx"] == hh["idx"])
    sent = support_sentence(orig["text"], hh["answer"])
    if sent is None:
        return None, "no_support_sentence"
    clean_t, corrupt_t = {0: orig["text"]}, {0: faults[hop][0]}
    for j in range(1, copies):
        m, r = make_mirror(llm, sent, hh["answer"], j, entail, avoid=[clean_t[i].lower() for i in range(1, j)] if j >= 3 else ())
        if m is None:
            return None, f"mirror_{r}"
        clean_t[j], corrupt_t[j] = m, _word(hh["answer"]).sub(swap, m)
    mirrors = [{"idx": MIRROR_IDX[j - 1], "title": f"{orig['title']} (mirror {j})", "text": clean_t[j]} for j in range(1, copies)]
    copy_idx = {0: hh["idx"], **{j: MIRROR_IDX[j - 1] for j in range(1, copies)}}
    runs: dict[frozenset, dict] = {}

    def run(corrupted: frozenset) -> dict:
        if corrupted not in runs:
            ps = []
            for p in base + mirrors:
                j = next((c for c, i in copy_idx.items() if i == p["idx"]), None)
                ps.append(dict(p, text=corrupt_t[j]) if j is not None and j in corrupted else dict(p))
            r = run_agent(llm, q["question"], ps, max_search, top_k)
            runs[corrupted] = {"answer": r["answer"], "correct": correct(r["answer"], q), "read": r["read"]}
        return runs[corrupted]

    if not run(frozenset())["correct"]:
        return None, "clean_with_mirrors_wrong"
    rows = {}
    for k in range(1, copies + 1):
        units = copy_names(q["id"], k)
        outcomes = {}
        for r in range(k + 1):
            for S in combinations(range(k), r):
                o = run(frozenset(range(k)) - frozenset(S))
                outcomes[key_of(units[j] for j in S)] = {"answer": o["answer"], "correct": o["correct"], "findings": [], "read": o["read"]}
        rows[str(k)] = {"bundle_id": f"{q['id']}:R{k}", "qid": q["id"], "tier": f"k{k}", "fault_units": units, "gold": q["answer"], "outcomes": outcomes, **analyze(outcomes, units)}
    return {"qid": q["id"], "swap": swap, "hop": hop, "copies": copies, "copy_idx": copy_idx, "clean_t": clean_t, "corrupt_t": corrupt_t, "rows": rows, "n_runs": len(runs)}, None


def _copies(units: list[str]) -> list[int]:
    return sorted(int(u.rsplit(":c", 1)[1]) for u in units)


def baselines(row: dict, copy_idx: dict) -> dict[str, list]:
    """Structure-only predictions of the minimal repair family (lists of restored copy indices)."""
    C = _copies(row["fault_units"])
    read = set(row["outcomes"][""]["read"])                       # all copies corrupted
    R = [c for c in C if copy_idx[c] in read]
    return {"all_copies": [C], "first_copy": [[C[0]]], "last_copy": [[C[-1]]], "all_singletons": [[c] for c in C], "read_set": [R] if R else []}


def summarize(records: list[dict], min_q: int = 30, min_failed: int = 20, min_nontrivial: float = 0.30, max_floor: float = 0.60) -> dict:
    per_k: dict = {}
    k2 = []
    for r in records:
        for k, row in r["rows"].items():
            c = per_k.setdefault(k, {"n": 0, "failed": 0, "absorbed": 0, "base_fail": 0, "regimes": {}})
            c["n"] += 1
            c[row["status"]] += 1
            if row["status"] == "failed":
                c["regimes"][row["regime"]] = c["regimes"].get(row["regime"], 0) + 1
                if k != "1":
                    k2.append((row, r["copy_idx"]))
    hits = {m: 0 for m in ("all_copies", "first_copy", "last_copy", "all_singletons", "read_set")}
    nontrivial = 0
    for row, ci in k2:
        truth = sorted(_copies(s) for s in row["minimal_sets"])
        b = baselines(row, ci)
        for m in hits:
            hits[m] += int(sorted(b[m]) == truth)
        nontrivial += int(sorted(b["read_set"]) != truth)
    n = len(k2)
    floor = {m: (h / n if n else 0.0) for m, h in hits.items()}
    nt = nontrivial / n if n else 0.0
    checks = {"D1_questions": len(records) >= min_q, "D2_failed_k2plus": n >= min_failed, "D3_nontrivial": nt >= min_nontrivial, "D4_floor": bool(n) and max(floor.values()) <= max_floor}
    return {"n_valid_questions": len(records), "per_k": per_k, "k2plus_failed": n, "nontrivial_share": nt, "structural_floor": floor, "checks": checks,
            "decision": "STAGE-D-PASS" if all(checks.values()) else "STAGE-D-FAIL"}
