#!/usr/bin/env python3
"""Health of every saved answer log, no model: lost lines, two different answers to one prompt, prompts cut off by the 4,096-token window, unfinished and empty answers.
python scripts\\audit_logs.py"""
from __future__ import annotations

import collections
import json

import reproduce_ablation_paper as R

WINDOW, NEAR = 4096, 130                                                  # a prompt that Ollama cut off reports a count close to the window


def audit(lines: list[str]) -> dict:
    c, seen = collections.Counter(), {}
    top = 0
    for s in lines:
        if not s.strip():
            continue
        try:
            x = json.loads(s)
        except json.JSONDecodeError:
            c["lost"] += 1
            continue
        if "response" not in x:
            return {}
        c["rows"] += 1
        k = x.get("key") or (x.get("evidence"), x.get("prompt"), x.get("qid"))
        c["two answers"] += k in seen and seen[k] != x["response"]
        seen[k] = x["response"]
        n = x.get("ptok") or 0
        top = max(top, n)
        c["cut"] += n >= WINDOW - NEAR
        c["unfinished"] += x.get("finish") != "stop"
        c["empty"] += not x["response"].strip()
        c["no count"] += not n
    return {**c, "top": top} if c["rows"] else {}


def main() -> int:
    L = ["# Saved answer logs", "", "| log | answers | lost lines | two different answers to one prompt | longest prompt, tokens | prompts near the window | unfinished | empty | no token count |", "|---|---|---|---|---|---|---|---|---|"]
    bad = 0
    for p in sorted(R.TABLES.glob("*.jsonl")):
        with p.open(encoding="utf-8", newline="\n") as f:                 # one line per answer, whatever characters the answer holds
            r = audit(f.read().split("\n"))
        if r:
            g = lambda k: r.get(k, 0)
            L.append(f"| {p.stem} | {g('rows')} | {g('lost')} | {g('two answers')} | {r['top']} | {g('cut')} | {g('unfinished')} | {g('empty')} | {g('no count')} |")
            bad += g("lost") + g("cut") + g("two answers")
    L += ["", f"**{'NOTHING LOST, NOTHING CUT OFF' if not bad else 'LOOK AT THIS'}**", "Unfinished and empty answers count as wrong in every arm. A lost line is asked again, so it changes no result. A prompt near the window must be looked at."]
    p = R.REPORTS / "LOG_AUDIT.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L) + f"\n\n-> reports/{p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
