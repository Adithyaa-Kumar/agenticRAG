"""Natural-language-inference check used to validate paraphrased copies of a fact (CPU only; the GPU belongs to the LLM)."""
from __future__ import annotations

from typing import Callable, Sequence

import numpy as np

Entailer = Callable[[str, str], float]      # (premise, hypothesis) -> P(entailment)


def to_probs(scores) -> np.ndarray:
    a = np.asarray(scores, dtype=float)
    if a.ndim == 1:
        a = a[None, :]
    if ((a >= 0) & (a <= 1)).all() and np.allclose(a.sum(axis=1), 1.0, atol=1e-3):
        return a                                     # already probabilities
    e = np.exp(a - a.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def entail_index(id2label: dict | None) -> int:
    for i, lab in (id2label or {}).items():
        if str(lab).lower().startswith("entail"):
            return int(i)
    return 1                                          # cross-encoder/nli-deberta-v3-base order: contradiction, entailment, neutral


class NLI:
    def __init__(self, path: str, device: str = "cpu"):
        from sentence_transformers import CrossEncoder
        self.model = CrossEncoder(path, device=device)
        cfg = getattr(self.model, "config", None) or getattr(getattr(self.model, "model", None), "config", None)
        self.idx = entail_index(getattr(cfg, "id2label", None))

    def probs(self, pairs: Sequence[tuple[str, str]]) -> list[float]:
        return [float(x) for x in to_probs(self.model.predict(list(pairs)))[:, self.idx]]

    def __call__(self, premise: str, hypothesis: str) -> float:
        return self.probs([(premise, hypothesis)])[0]

    def self_test(self) -> None:
        """Fail loudly before any real use if the label order looks wrong."""
        good = self("A man is playing a guitar on stage.", "A person is performing music.")
        bad = self("A man is playing a guitar on stage.", "Nobody is making any music.")
        if not (good >= 0.8 and bad <= 0.2):
            raise RuntimeError(f"NLI self-test failed (entail P: paraphrase {good:.2f}, contradiction {bad:.2f}); check label order of the model")


def stub_entailer(premise: str, hypothesis: str) -> float:
    """TEST-ONLY: high when the token overlap is high."""
    a, b = set(premise.lower().split()), set(hypothesis.lower().split())
    return 0.95 if len(a & b) / max(1, min(len(a), len(b))) >= 0.6 else 0.1
