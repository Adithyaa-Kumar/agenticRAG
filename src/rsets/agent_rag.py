"""C1 agentic multi-hop RAG v0: a ReAct-style loop over a small per-question paragraph pool with BM25 retrieval, plus certified content faults.
Prompts are frozen (version AGENT_VERSION); decoding is whatever the LLM wrapper uses (greedy in this project)."""
from __future__ import annotations

import math
import random
import re
from collections import Counter

AGENT_VERSION = 1
NOTES_AGENT_VERSION = 2   # v2: the agent keeps only short notes (never re-reads raw passages), so an early wrong note propagates

AGENT_SYS = ("You answer a multi-hop question by searching a small document collection. Each turn reply with exactly one line: either "
             "`SEARCH: <search query>` to look for more evidence, or `ANSWER: <short answer>` once the evidence read so far is enough. "
             "Use ONLY the evidence read so far (no outside knowledge). The answer must be a short entity or phrase.")
FINAL_SYS = "Give the final answer now using ONLY the evidence read so far. Reply with exactly one line: `ANSWER: <short answer>`."
CLOSED_SYS = "Answer the question with a short entity or phrase only. Reply with exactly one line: `ANSWER: <short answer>`."
_LINE = re.compile(r"^\s*(SEARCH|ANSWER)\s*:\s*(.+?)\s*$", re.I)
_TOK = re.compile(r"[a-z0-9]+")
STOP = set("a an the of in on at to for and or is are was were be been by with from that this which who whom what as it its".split())


def toks(s: str) -> list[str]:
    return [t for t in _TOK.findall(s.lower()) if t not in STOP]


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.tf = [Counter(toks(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = sum(self.len) / max(1, len(docs))
        df = Counter(t for c in self.tf for t in c)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.k1, self.b = k1, b

    def scores(self, query: str) -> list[float]:
        q = toks(query)
        out = []
        for c, ln in zip(self.tf, self.len):
            s = 0.0
            for t in q:
                if t in c:
                    s += self.idf[t] * c[t] * (self.k1 + 1) / (c[t] + self.k1 * (1 - self.b + self.b * ln / max(1e-9, self.avg)))
            out.append(s)
        return out


def _parse(text: str):
    for line in text.splitlines():
        m = _LINE.match(line)
        if m:
            return m.group(1).upper(), m.group(2)
    first = next((l.strip() for l in text.splitlines() if l.strip()), "")
    return "ANSWER", first


def _evidence_block(read: list[dict]) -> str:
    return "\n".join(f"[{i + 1}] {p['title']}: {p['text']}" for i, p in enumerate(read)) or "(no evidence read yet)"


def run_agent(llm, question: str, paragraphs: list[dict], max_search: int = 4, top_k: int = 2) -> dict:
    """paragraphs: [{'idx','title','text'}]. Returns {'answer','steps','read'} (read = paragraph idx in reading order)."""
    index = BM25([p["title"] + " " + p["text"] for p in paragraphs])
    read: list[dict] = []
    steps = []
    for _ in range(max_search):
        msgs = [{"role": "system", "content": AGENT_SYS}, {"role": "user", "content": f"Question: {question}\n\nEvidence read so far:\n{_evidence_block(read)}"}]
        kind, arg = _parse(llm.chat(msgs, max_tokens=60).text)
        if kind == "ANSWER":
            steps.append({"act": "answer", "arg": arg})
            return {"answer": arg, "steps": steps, "read": [p["idx"] for p in read]}
        sc = index.scores(arg)
        seen = {p["idx"] for p in read}
        order = [i for i in sorted(range(len(paragraphs)), key=lambda i: (-sc[i], i)) if paragraphs[i]["idx"] not in seen and sc[i] > 0][:top_k]
        for i in order:
            read.append(paragraphs[i])
        steps.append({"act": "search", "arg": arg, "got": [paragraphs[i]["idx"] for i in order]})
    msgs = [{"role": "system", "content": FINAL_SYS}, {"role": "user", "content": f"Question: {question}\n\nEvidence read so far:\n{_evidence_block(read)}"}]
    _, arg = _parse(llm.chat(msgs, max_tokens=40).text)
    steps.append({"act": "final", "arg": arg})
    return {"answer": arg, "steps": steps, "read": [p["idx"] for p in read]}


def closed_book(llm, question: str) -> str:
    return _parse(llm.chat([{"role": "system", "content": CLOSED_SYS}, {"role": "user", "content": f"Question: {question}"}], max_tokens=30).text)[1]


# ---- certified content faults ----
def _shape(s: str) -> str:
    t = s.split()
    if re.fullmatch(r"\d{4}", s.strip()):
        return "year"
    if re.fullmatch(r"[\d][\d,.\s]*", s.strip()):
        return "number"
    if t and all(w[:1].isupper() or w[:1].isdigit() or w.lower() in {"of", "the", "de", "la", "and", "in"} for w in t):
        return "cap"
    return "lower"


def make_fault(text: str, answer: str, other_answers: list[str], avoid: str, rng: random.Random):
    """Replace every whole-word occurrence of `answer` in `text` by a surface-shape-matched entity taken from other questions' hop answers.
    Returns (corrupt_text, swap) or None. Type match is by surface shape (year / number / capitalised phrase), not NER (v0 limitation)."""
    pat = re.compile(r"(?<!\w)" + re.escape(answer) + r"(?!\w)", re.I)
    if not pat.search(text):
        return None
    a_tok = set(toks(answer))
    shape, n = _shape(answer), len(answer.split())
    low_avoid = avoid.lower()
    cands = sorted({c for c in other_answers if _shape(c) == shape and abs(len(c.split()) - n) <= 1 and not (set(toks(c)) & a_tok)
                    and c.lower() not in low_avoid and c != answer})
    if not cands:
        return None
    swap = rng.choice(cands)
    return pat.sub(swap, text), swap


# ---- v2: notes agent (propagation by construction) ----
NOTES_AGENT_SYS = ("You answer a multi-hop question by searching a small document collection. Each turn reply with exactly one line: either "
                   "`SEARCH: <search query>` to look for more evidence, or `ANSWER: <short answer>` once your notes are enough. "
                   "Use ONLY your notes (no outside knowledge). The answer must be a short entity or phrase.")
NOTES_FINAL_SYS = "Give the final answer now using ONLY your notes. Reply with exactly one line: `ANSWER: <short answer>`."
READER_SYS = ("You read new passages to help answer a multi-hop question. Reply with exactly one line: `NOTE: <one sentence stating the fact from the "
              "new passages that is useful for the question, naming the key entities>`. Use ONLY the new passages.")
_NOTE = re.compile(r"^\s*NOTE\s*:\s*(.+?)\s*$", re.I)


def _notes_block(notes: list[str]) -> str:
    return "\n".join(f"- {n}" for n in notes) or "(no notes yet)"


def apply_note_faults(note: str, overrides: dict) -> tuple[str, set]:
    """overrides {hop: (answer, swap)}: replace every whole-word occurrence of the hop answer in the note. Returns (note, hops that applied)."""
    hit = set()
    for h, (ans, swap) in overrides.items():
        pat = re.compile(r"(?<!\w)" + re.escape(ans) + r"(?!\w)", re.I)
        if pat.search(note):
            note = pat.sub(swap, note)
            hit.add(h)
    return note, hit


def run_notes_agent(llm, question: str, paragraphs: list[dict], overrides: dict | None = None, max_search: int = 4, top_k: int = 2) -> dict:
    """Search -> read -> one-sentence NOTE (fault overrides applied to the note) -> next turn sees only question + notes. Returns answer, steps, read, notes, applied."""
    overrides = overrides or {}
    index = BM25([p["title"] + " " + p["text"] for p in paragraphs])
    read: list[dict] = []
    notes: list[str] = []
    steps, applied = [], set()
    for _ in range(max_search):
        msgs = [{"role": "system", "content": NOTES_AGENT_SYS}, {"role": "user", "content": f"Question: {question}\n\nNotes so far:\n{_notes_block(notes)}"}]
        kind, arg = _parse(llm.chat(msgs, max_tokens=60).text)
        if kind == "ANSWER":
            steps.append({"act": "answer", "arg": arg})
            return {"answer": arg, "steps": steps, "read": [p["idx"] for p in read], "notes": notes, "applied": sorted(applied)}
        sc = index.scores(arg)
        seen = {p["idx"] for p in read}
        order = [i for i in sorted(range(len(paragraphs)), key=lambda i: (-sc[i], i)) if paragraphs[i]["idx"] not in seen and sc[i] > 0][:top_k]
        new = [paragraphs[i] for i in order]
        read.extend(new)
        steps.append({"act": "search", "arg": arg, "got": [p["idx"] for p in new]})
        if not new:
            continue
        passages = "\n".join(f"[{i + 1}] {p['title']}: {p['text']}" for i, p in enumerate(new))
        raw = llm.chat([{"role": "system", "content": READER_SYS}, {"role": "user", "content": f"Question: {question}\n\nNotes so far:\n{_notes_block(notes)}\n\nNew passages:\n{passages}"}], max_tokens=80).text
        m = next((_NOTE.match(l) for l in raw.splitlines() if _NOTE.match(l)), None)
        note = m.group(1) if m else next((l.strip() for l in raw.splitlines() if l.strip()), "")
        note, hit = apply_note_faults(note, overrides)
        applied |= hit
        notes.append(note)
    _, arg = _parse(llm.chat([{"role": "system", "content": NOTES_FINAL_SYS}, {"role": "user", "content": f"Question: {question}\n\nNotes so far:\n{_notes_block(notes)}"}], max_tokens=40).text)
    steps.append({"act": "final", "arg": arg})
    return {"answer": arg, "steps": steps, "read": [p["idx"] for p in read], "notes": notes, "applied": sorted(applied)}
