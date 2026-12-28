import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import reproduce_ablation_paper as r

PLAIN = "Context:\n[1] A's town\nfirst [2] text\n\nmore\n\n[2] B\nsecond\n\nQuestion: who?\nAnswer:"
AGENT = "Rules\n\nQuestion: who?  \n\nEvidence:\n[1] title=\"C's\" score=1.500\nthird\n\n[2] title='D' score=-2.000\nfourth\n\nMemory (if any):\n(none)\n\nJSON:\n"


def test_swap_changes_only_the_evidence():
    b = r.build_prompts(PLAIN, AGENT)
    assert b["plain", "plain"] == PLAIN and b["agent", "agent"] == AGENT
    assert b["agent", "plain"] == "Context:\n[1] C's\nthird\n\n[2] D\nfourth\n\nQuestion: who?\nAnswer:"
    assert b["plain", "agent"] == AGENT.split("[1]")[0] + "[1] title=\"A's town\"\nfirst [2] text\n\nmore\n\n[2] title='B'\nsecond\n\nMemory (if any):\n(none)\n\nJSON:\n"
    assert b[r.NOSCORE] == AGENT.replace(" score=1.500", "").replace(" score=-2.000", "")


def test_prompt_that_cannot_be_rebuilt_is_refused():
    with pytest.raises((ValueError, AttributeError)):
        r.build_prompts(PLAIN.replace("Context", "Kontext"), AGENT)


def test_answers_and_contains():
    assert r.parse_answer("plain", " X ") == "X" and r.parse_answer("agent", 'ok {"answer": 5}') == "5" and r.parse_answer("agent", '{"answer": null}') == ""
    assert r.contains("It was the Nick Saban.", "Nick Saban") == 1 and r.contains("Nick", "Nick Saban") == 0


def _report(right, n=500):
    """right[(evidence, prompt)] = share of questions answered correctly; the paper's own two cells use the same shares"""
    ids = [f"q{i}" for i in range(3 * n)]
    say = lambda c, i: "yes it is" if (i * 7 % 100) < 100 * right[c] else "a very long and wrong answer that hedges"
    wrap = lambda c, t: t if c[1] == "plain" else '{"answer": "%s"}' % t
    data = {e: {q: {"gold": "yes it is", "pred": say((e, e), i), "ptok": 10} for i, q in enumerate(ids)} for e in ("plain", "agent")}
    done = {(*c, q): {"response": wrap(c, say(c, i)), "sec": 1.0, "ptok": 10} for c in r.CELLS for i, q in enumerate(ids)}
    return r.report([ids[k * n:(k + 1) * n] for k in range(3)], data, done, "m")


def test_verdicts():
    P, A = ("plain", "plain"), ("agent", "agent")
    prompt_only = _report({P: .43, A: .55, ("plain", "agent"): .55, ("agent", "plain"): .43})
    assert "REPRODUCTION: PASS" in prompt_only and "PROMPT? SUPPORTED" in prompt_only and "evidence explains 0%" in prompt_only
    evidence_only = _report({P: .43, A: .55, ("plain", "agent"): .43, ("agent", "plain"): .55})
    assert "PROMPT? KILLED" in evidence_only and "evidence explains 100%" in evidence_only
    assert "TRIAL SIZE" in _report({c: .5 for c in r.CELLS}, 20)


def test_repeat_limit_is_scored_as_wrong_not_retried_forever(monkeypatch):
    import io
    import urllib.error
    calls = []

    def fail(req, timeout):
        calls.append(1)
        raise urllib.error.HTTPError("u", 500, "x", {}, io.BytesIO(b"prediction aborted, token repeat limit reached"))

    monkeypatch.setattr(r.urllib.request, "urlopen", fail)
    monkeypatch.setattr(r.time, "sleep", lambda s: None)
    a = r.ask("http://x", "m", "agent", "p")
    assert a["finish"] == "repeat_limit" and r.parse_answer("agent", a["response"]) == "" and len(calls) == 2


def test_endless_json_is_cut_and_scored_as_wrong_but_a_finished_answer_is_kept(monkeypatch):
    import io
    import json
    sent, replies = [], ['{"answer": "Par' + " " * 50, '{"answer": "Paris"}' + "\n" * 50]

    def reply(req, timeout):
        sent.append(json.loads(req.data))
        text = replies[len(sent) - 1]
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": text}, "finish_reason": "length"}]}).encode())

    monkeypatch.setattr(r.urllib.request, "urlopen", reply)
    bad, good = r.ask("http://x", "m", "agent", "p"), r.ask("http://x", "m", "agent", "p")
    assert sent[0]["max_tokens"] == r.MAX_NEW and bad["response"] == "" and bad["raw"].startswith('{"answer": "Par') and bad["finish"] == "length"
    assert r.parse_answer("agent", good["response"]) == "Paris"
