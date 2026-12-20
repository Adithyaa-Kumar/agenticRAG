"""Parallel multi-agent RAG pipeline (v2): N specialists each read their own evidence slice, one arbiter decides.

Leak fixes in v2 (each closes a path by which the answer, or a competing claim, could reach the system outside the intended evidence):
  * distractors never mention the gold answer, its initialism, or any distinctive word of it (stem-aware), nor the swapped-in entity of a fault;
  * distractors never come from the same article as a gold fact, and never near-duplicate a gold fact (token Jaccard);
  * the arbiter may not guess: it answers UNKNOWN when the findings do not support an answer (no parametric-knowledge fallback);
  * specialists are told to use only the evidence.
Evidence unit = one MultiHop-RAG `fact` sentence. Gold facts are dealt round-robin to specialists; every slice is padded with seeded distractors.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Sequence

import yaml

from rsets.data import evidence_texts, norm
from rsets.scoring import GENERIC, clean_prediction, stem

PIPELINE_VERSION = 3

SPEC_SYS = ("You are a research specialist in a team. You get a multi-part question and a few evidence snippets; other specialists hold the other parts. "
            "Using ONLY the evidence (no outside knowledge), write ONE short sentence that reports what the evidence says about the people, "
            "organizations, places or events the question asks about, even if it covers only part of the question. Name the entity involved. "
            "Write exactly NONE only if no snippet mentions anything related to the question.")
ARB_SYS = ("You are the final decision maker. Specialists reported findings about the question. Answer using ONLY their findings. "
           "Reply with only the answer (a name or short phrase), no explanation. If the findings do not support an answer, reply exactly: UNKNOWN")
STOP_TERMS = {"the", "and", "for", "inc", "corp", "ltd", "llc", "of"} | set(GENERIC)


@dataclass(frozen=True)
class Unit:
    uid: str
    text: str
    role: str  # "gold" | "distractor"


@dataclass(frozen=True)
class PipelineCfg:
    n_specialists: int = 3
    distractors_per_specialist: int = 2
    finding_max_tokens: int = 80
    answer_max_tokens: int = 16
    seed: int = 0
    exclude_gold_mention: bool = True
    max_jaccard_with_gold: float = 0.6


@dataclass(frozen=True)
class PipelineResult:
    answer: str
    findings: tuple


@dataclass(frozen=True)
class Terms:
    tokens: frozenset      # distinctive word stems
    initialism: str        # "sbf" for "Sam Bankman-Fried", else ""
    phrase: str            # full normalized phrase


@dataclass(frozen=True)
class PoolFact:
    text: str
    norm: str
    toks: frozenset
    stems: frozenset       # raw tokens and their stems
    article: str


def load_cfg(path: str | Path) -> tuple[PipelineCfg, dict]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    known = {f.name for f in fields(PipelineCfg)}
    return PipelineCfg(**{k: v for k, v in raw.items() if k in known}), raw


def terms_of(entity: str) -> Terms:
    toks = norm(re.sub(r"\([^)]*\)", " ", entity or "")).split()
    if toks and toks[0] == "the":
        toks = toks[1:]
    ini = "".join(t[0] for t in toks) if len(toks) >= 2 else ""
    return Terms(frozenset(stem(t) for t in toks if len(t) >= 3 and t not in STOP_TERMS), ini if len(ini) >= 2 else "", " ".join(toks))


def article_key(evidence_item: dict) -> str:
    return str(evidence_item.get("url") or evidence_item.get("title") or "")


def pool_fact(text: str, article: str = "") -> PoolFact:
    n = norm(text)
    toks = frozenset(n.split())
    return PoolFact(text, n, toks, toks | frozenset(stem(t) for t in toks), article)


def distractor_pool(queries: Sequence[dict]) -> list[PoolFact]:
    """Unique facts across all queries (stable order) with their source article."""
    seen, pool = set(), []
    for q in queries:
        for e in q.get("evidence_list", []):
            t = e.get("fact")
            n = norm(t) if t else ""
            if n and n not in seen:
                seen.add(n)
                pool.append(pool_fact(t, article_key(e)))
    return pool


def leaks(fact: PoolFact, terms: Terms) -> bool:
    """True if the fact mentions the entity by phrase, distinctive word, or initialism."""
    if not terms.tokens and not terms.initialism:
        return False
    return (bool(terms.tokens & fact.stems) or (terms.initialism != "" and terms.initialism in fact.stems)
            or (len(terms.phrase) >= 4 and terms.phrase in fact.norm))


def _jaccard(a: frozenset, b: frozenset) -> float:
    return len(a & b) / len(a | b) if (a or b) else 0.0


def _bans(gold_answer: str, forbidden: Sequence[str], cfg: PipelineCfg) -> list[Terms]:
    return ([terms_of(gold_answer)] if cfg.exclude_gold_mention else []) + [terms_of(f) for f in forbidden]


def assign_slices(qid: str, gold_facts: Sequence[str], gold_answer: str, pool: list[PoolFact], cfg: PipelineCfg,
                  gold_articles: Sequence[str] = (), forbidden: Sequence[str] = ()) -> list[list[Unit]]:
    slices: list[list[Unit]] = [[] for _ in range(cfg.n_specialists)]
    for k, text in enumerate(gold_facts):
        slices[k % cfg.n_specialists].append(Unit(f"{qid}:g{k}", text, "gold"))
    gold_norms = {norm(t) for t in gold_facts}
    gold_toks = [frozenset(norm(t).split()) for t in gold_facts]
    arts = {a for a in gold_articles if a}
    bans = _bans(gold_answer, forbidden, cfg)
    cands = [f for f in pool if f.norm not in gold_norms and f.article not in arts and not any(leaks(f, b) for b in bans)
             and all(_jaccard(f.toks, g) < cfg.max_jaccard_with_gold for g in gold_toks)]
    need = cfg.distractors_per_specialist
    if len(cands) < need * cfg.n_specialists:
        raise ValueError(f"only {len(cands)} admissible distractors for {qid}")
    for s in range(cfg.n_specialists):
        rng = random.Random(f"{cfg.seed}:{qid}:{s}")
        picks = rng.sample(cands, need)
        slices[s] += [Unit(f"{qid}:d{s}.{j}", f.text, "distractor") for j, f in enumerate(picks)]
        rng.shuffle(slices[s])
    return slices


def leak_violations(units: Sequence[dict], gold_answer: str, gold_facts: Sequence[str], gold_articles: Sequence[str],
                    forbidden: Sequence[str], cfg: PipelineCfg, article_of: dict[str, str]) -> list[str]:
    """Independent re-check of every distractor unit of a built bundle; an empty list means no leak."""
    bad, bans = [], _bans(gold_answer, forbidden, cfg)
    gold_toks = [frozenset(norm(t).split()) for t in gold_facts]
    arts = {a for a in gold_articles if a}
    for u in units:
        if u["role"] != "distractor":
            continue
        pf = pool_fact(u["clean"], article_of.get(norm(u["clean"]), ""))
        if any(leaks(pf, b) for b in bans):
            bad.append(f"{u['uid']}: mentions gold answer or swapped entity")
        if pf.article and pf.article in arts:
            bad.append(f"{u['uid']}: same article as a gold fact")
        if any(_jaccard(pf.toks, g) >= cfg.max_jaccard_with_gold for g in gold_toks):
            bad.append(f"{u['uid']}: near-duplicate of a gold fact")
    return bad


def specialist_messages(question: str, texts: Sequence[str]) -> list[dict]:
    ev = "\n".join(f"- {t}" for t in texts)
    return [{"role": "system", "content": SPEC_SYS}, {"role": "user", "content": f"Question: {question}\n\nEvidence:\n{ev}\n\nFinding:"}]


def arbiter_messages(question: str, findings: Sequence[str]) -> list[dict]:
    fs = "\n".join(f"{i}. {f}" for i, f in enumerate(findings, 1))
    return [{"role": "system", "content": ARB_SYS}, {"role": "user", "content": f"Question: {question}\n\nSpecialist findings:\n{fs}\n\nAnswer:"}]


def one_line(text: str) -> str:
    t = re.sub(r"\s+", " ", text or "").strip()
    return t or "NONE"


def is_none(finding: str) -> bool:
    return re.fullmatch(r"none\W*", finding.strip(), flags=re.I) is not None


def run_pipeline(llm, question: str, slice_texts: Sequence[Sequence[str]], cfg: PipelineCfg) -> PipelineResult:
    findings = tuple(one_line(llm.chat(specialist_messages(question, t), max_tokens=cfg.finding_max_tokens).text) for t in slice_texts)
    ans = clean_prediction(llm.chat(arbiter_messages(question, findings), max_tokens=cfg.answer_max_tokens).text)
    return PipelineResult(ans, findings)
