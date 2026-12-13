"""Answer scoring for entity-valued questions."""
from __future__ import annotations

import re
from collections import Counter

from rsets.data import norm


def tokens(s: str) -> list[str]:
    return norm(s).split()


def token_f1(pred: str, gold: str) -> float:
    p, g = tokens(pred), tokens(gold)
    if not p or not g:
        return 0.0
    common = sum((Counter(p) & Counter(g)).values())
    if common == 0:
        return 0.0
    prec, rec = common / len(p), common / len(g)
    return 2 * prec * rec / (prec + rec)


def entity_correct(pred: str, gold: str, threshold: float = 0.5) -> bool:
    return token_f1(pred, gold) >= threshold


def clean_prediction(text: str) -> str:
    """First non-empty line, 'Answer:' prefix and trailing period removed."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        return ""
    first = re.sub(r"^(final\s+)?answer\s*[:\-]\s*", "", lines[0], flags=re.I)
    return first.strip().rstrip(".").strip()
