"""Data audit for MultiHop-RAG: how much natural redundancy (near-duplicate articles) exists around the evidence?

Near-duplicate = TF-IDF cosine >= threshold between article bodies; connected components are 'story clusters'.
Several thresholds are reported so the dependence tiers (none / medium / high) can be chosen from data, not guessed.
"""
from __future__ import annotations

from collections import Counter
from statistics import mean, median
from typing import Optional

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import TfidfVectorizer

THRESHOLDS = (0.9, 0.8, 0.6, 0.4)


def norm_title(t: Optional[str]) -> str:
    return " ".join(str(t or "").lower().split())


def build_index(corpus: list[dict]) -> dict[str, int]:
    idx: dict[str, int] = {}
    for i, d in enumerate(corpus):
        if d.get("url"):
            idx.setdefault("u:" + str(d["url"]).strip(), i)
        if d.get("title"):
            idx.setdefault("t:" + norm_title(d["title"]), i)
    return idx


def match_evidence(ev: dict, idx: dict[str, int]) -> Optional[int]:
    if ev.get("url") and "u:" + str(ev["url"]).strip() in idx:
        return idx["u:" + str(ev["url"]).strip()]
    return idx.get("t:" + norm_title(ev.get("title")))


def similarity(corpus: list[dict]) -> csr_matrix:
    texts = [(d.get("title") or "") + ". " + (d.get("body") or "") for d in corpus]
    x = TfidfVectorizer(sublinear_tf=True, stop_words="english", max_features=50000).fit_transform(texts)
    return (x @ x.T).tocsr()


def components(sim: csr_matrix, thr: float) -> np.ndarray:
    adj = sim.copy()
    adj.setdiag(0)
    adj.data = (adj.data >= thr).astype(np.int8)
    adj.eliminate_zeros()
    return connected_components(adj, directed=False)[1]


def summarize(queries: list[dict], corpus: list[dict], thresholds=THRESHOLDS) -> dict:
    idx = build_index(corpus)
    ev_rows = [[match_evidence(e, idx) for e in q.get("evidence_list", [])] for q in queries]
    n_ev = sum(len(r) for r in ev_rows)
    n_matched = sum(m is not None for r in ev_rows for m in r)
    out = {
        "n_queries": len(queries), "n_corpus_docs": len(corpus),
        "question_types": dict(Counter(q.get("question_type") for q in queries)),
        "evidence_per_query": dict(sorted(Counter(len(q.get("evidence_list", [])) for q in queries).items())),
        "evidence_items": n_ev, "evidence_matched_to_corpus": n_matched,
        "evidence_match_rate": round(n_matched / n_ev, 4) if n_ev else None,
        "distinct_sources_per_query_mean": round(mean(
            len({e.get("source") for e in q.get("evidence_list", [])}) for q in queries), 3) if queries else None,
        "by_threshold": {},
    }
    sim = similarity(corpus)
    for thr in thresholds:
        lab = components(sim, thr)
        sizes = Counter(lab.tolist())
        multi = {c for c, n in sizes.items() if n >= 2}
        any_red = all_red = counted = 0
        for r in ev_rows:
            docs = [m for m in r if m is not None]
            if not docs:
                continue
            counted += 1
            flags = [lab[m] in multi for m in docs]
            any_red += any(flags)
            all_red += all(flags)
        out["by_threshold"][str(thr)] = {
            "clusters": len(sizes), "docs_in_multi_doc_clusters": sum(sizes[c] for c in multi),
            "largest_cluster": max(sizes.values()) if sizes else 0,
            "queries_with_evidence": counted,
            "frac_queries_any_evidence_doc_redundant": round(any_red / counted, 4) if counted else None,
            "frac_queries_all_evidence_docs_redundant": round(all_red / counted, 4) if counted else None,
        }
    return out
