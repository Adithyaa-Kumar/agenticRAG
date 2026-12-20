"""Entity typing, mention finding and swap selection for certified-span fact corruption.

Typing: a single NER tag is unreliable ("SBF" -> ORG, "The All Blacks" -> WORK_OF_ART), so the type of a gold answer is the MAJORITY label of
its verbatim mentions across the whole fact corpus, and swap candidates are entities whose majority label equals it.
Mentions inside a fact are found with the scorer itself (aliases, initialisms, surnames), so "answer-bearing" means what "correct" means.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Callable, Optional, Sequence

from rsets.pipeline import terms_of
from rsets.scoring import entity_correct, match

ALLOWED_LABELS = ("PERSON", "ORG", "GPE", "NORP")
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9'\u2019&\-\.]*")
Tagger = Callable[[Sequence[str]], list]           # list[str] -> list[list[(surface, label)]]


def canon(surface: str) -> str:
    s = re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", " ", surface or "")).strip()
    return re.sub(r"^the\s+", "", s, flags=re.I)


def spacy_tagger(model: str = "en_core_web_sm") -> Tagger:
    import spacy
    nlp = spacy.load(model, disable=["lemmatizer"])

    def tag_many(texts: Sequence[str]) -> list:
        return [[(e.text, e.label_) for e in doc.ents] for doc in nlp.pipe(texts, batch_size=64)]
    return tag_many


def build_entity_stats(texts: Sequence[str], tag_many: Tagger) -> dict:
    labels: dict[str, Counter] = defaultdict(Counter)
    for ents in tag_many(list(texts)):
        for surface, label in ents:
            key = canon(surface)
            if key:
                labels[key][label] += 1
    return {k: {"label": c.most_common(1)[0][0], "count": sum(c.values())} for k, c in labels.items()}


def gold_label(gold: str, stats: dict, min_count: int = 2) -> Optional[str]:
    st = stats.get(canon(gold))
    return st["label"] if st and st["count"] >= min_count and st["label"] in ALLOWED_LABELS else None


def choose_swap(label: str, gold: str, stats: dict, rng, min_count: int = 3) -> Optional[str]:
    """A frequent entity of the same type that shares nothing distinctive with the gold answer."""
    g = terms_of(gold)
    cands = sorted(k for k, v in stats.items()
                   if v["label"] == label and v["count"] >= min_count and len(k) >= 3
                   and not entity_correct(k, gold) and not entity_correct(gold, k)
                   and not (terms_of(k).tokens & g.tokens) and k.lower() not in g.phrase)
    return rng.choice(cands) if cands else None


def tokenize_spans(text: str) -> list[tuple[int, int]]:
    out = []
    for m in _TOKEN.finditer(text):
        s, e = m.start(), m.end()
        while e > s and text[e - 1] in ".-&'\u2019":
            e -= 1
        if text[s:e].lower().endswith(("'s", "\u2019s")):
            e -= 2
        if e > s:
            out.append((s, e))
    return out


def find_mentions(text: str, gold: str, thresholds: Sequence[float] = (0.66, 0.5), max_window: int = 6) -> list[tuple[int, int]]:
    """Character spans of `text` that the scorer accepts as the gold answer (alias, initialism, surname, full name); non-overlapping."""
    toks = tokenize_spans(text)
    for thr in thresholds:
        cands = []
        for i in range(len(toks)):
            for j in range(i, min(i + max_window, len(toks))):
                if j > i and text[toks[j - 1][1]:toks[j][0]].strip(" ") != "":
                    break                                   # a window never crosses punctuation
                span = (toks[i][0], toks[j][1])
                f1, contained = match(text[span[0]:span[1]], gold)
                if contained and f1 >= thr:
                    cands.append((f1, -(span[1] - span[0]), -span[0], span))       # best F1, then SHORTEST window, then earliest
        if cands:
            chosen: list[tuple[int, int]] = []
            for _, _, _, sp in sorted(cands, reverse=True):
                if all(sp[1] <= c[0] or sp[0] >= c[1] for c in chosen):
                    chosen.append(sp)
            return sorted(chosen)
    return []


def corrupt_text(text: str, spans: Sequence[tuple[int, int]], swap: str) -> str:
    out = text
    for s, e in sorted(spans, reverse=True):
        if out[max(0, s - 4):s].lower() == "the ":
            s -= 4                                          # "the Google" -> "Elon Musk", not "the Elon Musk"
        out = out[:s] + swap + out[e:]
    return out


def stub_tagger(texts: Sequence[str]) -> list:
    """TEST-ONLY tagger: 'Name Corp/Inc/Group' -> ORG."""
    return [[(m.group(0), "ORG") for m in re.finditer(r"[A-Z][a-z]+ (?:Corp|Inc|Group)", t)] for t in texts]
