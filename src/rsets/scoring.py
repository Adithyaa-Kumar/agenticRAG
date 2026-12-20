"""Answer scoring for entity-valued questions (v2).

Rules (all general, none tuned to a single answer):
  1. gold parentheticals are dropped          "The All Blacks (New Zealand national rugby team)" -> "The All Blacks"
  2. leading article 'the' and possessive 's are dropped; generic entity-type nouns (team, company, ...) are dropped
  3. tokens match exactly, as singular/plural, or (single-token predictions only) when the prediction is a prefix of a gold token   "Fed" ~ "Federal"
  4. initialisms match: a single token equal to the initials of the other side's tokens   "SBF" ~ "Sam Bankman-Fried"
  5. a conjunctive gold ("A and B", "A & B") requires the prediction to cover every conjunct
  6. containment: every token of the shorter answer must be matched inside the longer one ("Federal Bank" != "Federal Reserve")
  7. score = token-level F1 over matched tokens; correct if contained AND F1 >= threshold (configs/scoring.yaml)
"""
from __future__ import annotations

import re

from rsets.data import norm

SCORER_VERSION = 3
GENERIC = {"team", "club", "company", "organization", "organisation", "institution", "exchange", "corporation",
           "corp", "inc", "ltd", "llc", "plc"}          # entity-type and company-form words carry no identity


def _clean(s: str, drop_parentheticals: bool) -> list[str]:
    s = re.sub(r"\([^)]*\)", " ", s or "") if drop_parentheticals else (s or "")
    toks = norm(s).split()
    if toks and toks[0] == "the":
        toks = toks[1:]
    toks = [t for t in toks if t != "s"]
    kept = [t for t in toks if t not in GENERIC]
    return kept or toks


def tokens(s: str) -> list[str]:
    return norm(s).split()


def _stem(t: str) -> str:
    return t[:-1] if len(t) >= 4 and t.endswith("s") else t


stem = _stem


def _tok_match(p: str, g: str, allow_prefix: bool = False) -> bool:
    if p == g or _stem(p) == _stem(g):
        return True
    return allow_prefix and len(p) >= 3 and g.startswith(p)      # abbreviation direction only: "fed" -> "federal"


def _initialism(single: str, others: list[str]) -> bool:
    return len(others) >= 2 and len(single) >= 2 and single == "".join(t[0] for t in others)


def _covers_all_conjuncts(p: list[str], gold: str) -> bool:
    parts = re.split(r"\s+(?:and|&)\s+", re.sub(r"\([^)]*\)", " ", gold or ""), flags=re.I)
    if len(parts) < 2:
        return True
    return all(any(_tok_match(t, u, len(p) == 1) for t in p for u in _clean(part, False)) for part in parts if _clean(part, False))


def match(pred: str, gold: str) -> tuple[float, bool]:
    """(token F1 over matched tokens, shorter answer fully contained in the longer one)."""
    p, g = _clean(pred, drop_parentheticals=False), _clean(gold, drop_parentheticals=True)
    if not p or not g or not _covers_all_conjuncts(p, gold):
        return 0.0, False
    if (len(p) == 1 and _initialism(p[0], g)) or (len(g) == 1 and _initialism(g[0], p)):
        return 1.0, True
    unmatched, common = list(g), 0
    for t in p:
        for j, u in enumerate(unmatched):
            if _tok_match(t, u, len(p) == 1):
                common += 1
                del unmatched[j]
                break
    if common == 0:
        return 0.0, False
    prec, rec = common / len(p), common / len(g)
    return 2 * prec * rec / (prec + rec), common == min(len(p), len(g))


def token_f1(pred: str, gold: str) -> float:
    return match(pred, gold)[0]


def entity_correct(pred: str, gold: str, threshold: float = 0.5) -> bool:
    f1, contained = match(pred, gold)
    return contained and f1 >= threshold


def clean_prediction(text: str) -> str:
    """First non-empty line, 'Answer:' prefix and trailing period removed."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        return ""
    first = re.sub(r"^(final\s+)?answer\s*[:\-]\s*", "", lines[0], flags=re.I)
    return first.strip().rstrip(".").strip()
