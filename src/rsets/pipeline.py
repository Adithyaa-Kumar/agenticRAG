"""Parallel multi-agent RAG pipeline: N specialists each read their own evidence slice, one arbiter decides.

Evidence unit = one MultiHop-RAG `fact` sentence. Gold facts are dealt round-robin to specialists; every slice is
padded with seeded distractor facts from other queries. The arbiter sees only the specialists' findings.
All LLM calls go through the llm object passed in (use CachedLLM so repeated sub-runs are free).
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Sequence

import yaml

from rsets.data import evidence_texts, norm
from rsets.scoring import clean_prediction

SPEC_SYS = ("You are a research specialist. You get a question and a few evidence snippets. Write ONE short sentence "
            "stating what the evidence says that helps answer the question. If nothing in the evidence is relevant, "
            "write exactly: NONE")
ARB_SYS = ("You are the final decision maker. Specialists reported findings about the question. Answer using only their "
           "findings. Reply with only the answer (a name or short phrase), no explanation. If no finding helps, give your best guess.")


@dataclass(frozen=True)
class Unit:
    uid: str
    text: str
    role: str  # "gold" | "distractor"


@dataclass(frozen=True)
class PipelineCfg:
    n_specialists: int = 3
    distractors_per_specialist: int = 2
    finding_max_tokens: int = 60
    answer_max_tokens: int = 16
    seed: int = 0
    exclude_gold_mention: bool = True


@dataclass(frozen=True)
class PipelineResult:
    answer: str
    findings: tuple


def load_cfg(path: str | Path) -> tuple[PipelineCfg, dict]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    known = {f.name for f in fields(PipelineCfg)}
    return PipelineCfg(**{k: v for k, v in raw.items() if k in known}), raw


def distractor_pool(queries: Sequence[dict]) -> list[tuple[str, str]]:
    """Unique (text, normalized text) facts across all queries, in stable order."""
    seen, pool = set(), []
    for q in queries:
        for t in evidence_texts(q):
            n = norm(t)
            if n and n not in seen:
                seen.add(n)
                pool.append((t, n))
    return pool


def assign_slices(qid: str, gold_facts: Sequence[str], gold_answer: str, pool: list[tuple[str, str]],
                  cfg: PipelineCfg) -> list[list[Unit]]:
    slices: list[list[Unit]] = [[] for _ in range(cfg.n_specialists)]
    for k, text in enumerate(gold_facts):
        slices[k % cfg.n_specialists].append(Unit(f"{qid}:g{k}", text, "gold"))
    own = {norm(t) for t in gold_facts}
    ga = norm(gold_answer)
    cands = [t for t, n in pool if n not in own and not (cfg.exclude_gold_mention and ga and ga in n)]
    for s in range(cfg.n_specialists):
        rng = random.Random(f"{cfg.seed}:{qid}:{s}")
        picks = rng.sample(cands, cfg.distractors_per_specialist)
        slices[s] += [Unit(f"{qid}:d{s}.{j}", t, "distractor") for j, t in enumerate(picks)]
        rng.shuffle(slices[s])
    return slices


def specialist_messages(question: str, texts: Sequence[str]) -> list[dict]:
    ev = "\n".join(f"- {t}" for t in texts)
    return [{"role": "system", "content": SPEC_SYS},
            {"role": "user", "content": f"Question: {question}\n\nEvidence:\n{ev}\n\nFinding:"}]


def arbiter_messages(question: str, findings: Sequence[str]) -> list[dict]:
    fs = "\n".join(f"{i}. {f}" for i, f in enumerate(findings, 1))
    return [{"role": "system", "content": ARB_SYS},
            {"role": "user", "content": f"Question: {question}\n\nSpecialist findings:\n{fs}\n\nAnswer:"}]


def one_line(text: str) -> str:
    t = re.sub(r"\s+", " ", text or "").strip()
    return t or "NONE"


def is_none(finding: str) -> bool:
    return re.fullmatch(r"none\W*", finding.strip(), flags=re.I) is not None


def run_pipeline(llm, question: str, slice_texts: Sequence[Sequence[str]], cfg: PipelineCfg) -> PipelineResult:
    findings = tuple(one_line(llm.chat(specialist_messages(question, t), max_tokens=cfg.finding_max_tokens).text)
                     for t in slice_texts)
    ans = clean_prediction(llm.chat(arbiter_messages(question, findings), max_tokens=cfg.answer_max_tokens).text)
    return PipelineResult(ans, findings)
