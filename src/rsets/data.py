"""MultiHop-RAG loading and light answer normalisation."""
from __future__ import annotations

import json
import re
from pathlib import Path


def _find(root: Path, prefix: str) -> Path:
    for p in sorted(root.rglob("*.json")):
        if p.name.lower().startswith(prefix):
            return p
    raise FileNotFoundError(f"no '{prefix}*.json' under {root}")


def load_multihoprag(raw_dir: str | Path) -> tuple[list[dict], list[dict]]:
    root = Path(raw_dir)
    with _find(root, "multihoprag").open("r", encoding="utf-8") as f:
        queries = json.load(f)
    with _find(root, "corpus").open("r", encoding="utf-8") as f:
        corpus = json.load(f)
    return queries, corpus


def evidence_texts(q: dict) -> list[str]:
    return [e["fact"] for e in q.get("evidence_list", []) if e.get("fact")]


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", str(s).lower())).strip()


def contains_match(pred: str, gold: str) -> bool:
    g = norm(gold)
    return bool(g) and g in norm(pred)
