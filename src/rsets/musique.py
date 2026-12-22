"""MuSiQue-Ans loading (CC BY 4.0, https://github.com/stonybrooknlp/musique) and the hop structure C1 needs."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


def sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def load_musique(path: str | Path) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def hop_info(q: dict, hops: int = 3):
    """Per-hop supporting paragraph and answer, or (None, reason). Requires an answerable k-hop question whose hop answers occur verbatim in their paragraph."""
    if not q.get("answerable", True):
        return None, "unanswerable"
    dec = q.get("question_decomposition", [])
    if len(dec) != hops:
        return None, "wrong_hops"
    by_idx = {p["idx"]: p for p in q["paragraphs"]}
    out, used = [], set()
    for i, st in enumerate(dec, 1):
        pi = st.get("paragraph_support_idx")
        if pi not in by_idx or pi in used:
            return None, "bad_support"
        used.add(pi)
        ans, text = str(st["answer"]).strip(), by_idx[pi]["paragraph_text"]
        if not ans or not re.search(r"(?<!\w)" + re.escape(ans) + r"(?!\w)", text, re.I):
            return None, "answer_not_verbatim"
        out.append({"hop": i, "idx": pi, "answer": ans})
    return out, None


def pool(q: dict) -> list[dict]:
    return [{"idx": p["idx"], "title": p["title"], "text": p["paragraph_text"]} for p in q["paragraphs"]]


def gold_answers(q: dict) -> list[str]:
    return [q["answer"]] + list(q.get("answer_aliases", []))
