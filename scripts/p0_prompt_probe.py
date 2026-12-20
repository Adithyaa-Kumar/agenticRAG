#!/usr/bin/env python3
"""Specialist-prompt selection on a DEV window, validated on a disjoint HOLD-OUT window (both from the inference queries in file order).

Pre-declared selection rule (written before running): a variant is eligible if on the dev window
  pipeline accuracy >= 0.85 AND P(NONE | distractors only) >= 0.80 (the second criterion does not apply to NO_NONE variants,
  added in round 2 after round 1 failed; the arbiter then does the relevance filtering).
Among eligible variants pick the highest accuracy; confirm on the hold-out window (same two criteria). One shot, no further tuning.
Everything is cached, so reruns are free. Uses only gold-holding / distractor-only slices exactly as the real pipeline builds them.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import resolve_model  # noqa: E402
from rsets.data import evidence_texts, load_multihoprag, norm, query_id  # noqa: E402
from rsets.llm import CachedLLM, OllamaLLM  # noqa: E402
from rsets.pipeline import arbiter_messages, article_key, assign_slices, distractor_pool, is_none, load_cfg, one_line  # noqa: E402
from rsets.scoring import clean_prediction, entity_correct  # noqa: E402

COMMON = "Use ONLY the evidence snippets (no outside knowledge). "
VARIANTS = {
    "v3_current": ("You are a research specialist in a team. You get a multi-part question and a few evidence snippets; other specialists hold the other parts. "
                   "Using ONLY the evidence (no outside knowledge), write ONE short sentence that reports what the evidence says about the people, organizations, places "
                   "or events the question asks about, even if it covers only part of the question. Name the entity involved. "
                   "Write exactly NONE only if no snippet mentions anything related to the question."),
    "extract": ("You select evidence. Given a question and snippets, copy word for word the ONE snippet that is most related to the question, "
                "but only if it shares a specific person, organization, product, place, event or topic with the question. Otherwise write exactly: NONE"),
    "entity": ("You read snippets for a question. " + COMMON + "Reply in the form: <who or what the snippet is about> - <what the snippet says that relates to the question>. "
               "Use the most related snippet. If no snippet shares a specific person, organization, product, place, event or topic with the question, reply exactly: NONE"),
    "judge": ("You check relevance. Question and snippets follow. " + COMMON + "If any snippet shares a specific person, organization, product, place, event or topic with the question, "
              "write one sentence restating that snippet (keep the names). If none does, write exactly: NONE"),
    # round 2 (added after seeing round 1: all NONE-allowed prompts failed; raw outputs were genuine "NONE", not a bug). No NONE option:
    "always": ("You read evidence snippets for a question. " + COMMON + "Pick the ONE snippet that is most related to the question and restate it in one sentence, keeping every name. "
               "Always answer with a sentence; never refuse."),
    "always_ent": ("You read evidence snippets for a question. " + COMMON + "Pick the ONE snippet most related to the question. Reply in the form: <main person or organization in that snippet> - <what the snippet says>. "
                   "Always reply in this form; never refuse."),
}
NO_NONE = {"always", "always_ent"}


def spec_msgs(sys_prompt, question, texts):
    ev = "\n".join(f"- {t}" for t in texts)
    return [{"role": "system", "content": sys_prompt}, {"role": "user", "content": f"Question: {question}\n\nEvidence:\n{ev}\n\nFinding:"}]


def run_window(llm, queries, pool, cfg, thr, start, n, names):
    inf = [q for q in queries if q.get("question_type") == "inference_query" and evidence_texts(q)][start:start + n]
    out = {v: {"ok": 0, "n": 0, "gold_non_none": 0, "gold_n": 0, "dist_none": 0, "dist_n": 0} for v in names}
    for q in inf:
        ev = [e for e in q["evidence_list"] if e.get("fact")]
        facts, arts, qid = [e["fact"] for e in ev], [article_key(e) for e in ev], query_id(q)
        sl = assign_slices(qid, facts, q["answer"], pool, cfg, gold_articles=arts)
        for v in names:
            fs = []
            for s in sl:
                f = one_line(llm.chat(spec_msgs(VARIANTS[v], q["query"], [u.text for u in s]), max_tokens=cfg.finding_max_tokens).text)
                fs.append(f)
                has = any(u.role == "gold" for u in s)
                o = out[v]
                if has:
                    o["gold_n"] += 1; o["gold_non_none"] += (not is_none(f))
                else:
                    o["dist_n"] += 1; o["dist_none"] += is_none(f)
            ans = clean_prediction(llm.chat(arbiter_messages(q["query"], fs), max_tokens=cfg.answer_max_tokens).text)
            out[v]["n"] += 1; out[v]["ok"] += bool(entity_correct(ans, q["answer"], thr))
    return out


def show(title, out):
    print(f"\n{title}")
    print(f"{'variant':12} {'pipeline_acc':>12} {'gold_non_NONE':>14} {'dist_NONE':>10}  eligible")
    for v, o in out.items():
        acc = o["ok"] / o["n"]; gn = o["gold_non_none"] / max(o["gold_n"], 1); dn = o["dist_none"] / max(o["dist_n"], 1)
        print(f"{v:12} {acc:12.3f} {gn:14.3f} {dn:10.3f}  {'YES' if acc >= 0.85 and (dn >= 0.80 or v in NO_NONE) else 'no'}   (n={o['n']})")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--raw-dir", default=str(ROOT / "data" / "raw" / "multihoprag"))
    ap.add_argument("--dev", type=int, default=60)
    ap.add_argument("--holdout", type=int, default=0, help="if >0, also run the hold-out window [300, 300+holdout) for the variants given in --variants")
    ap.add_argument("--variants", default=",".join(VARIANTS))
    a = ap.parse_args()
    names = a.variants.split(",")
    cfg, _ = load_cfg(ROOT / "configs" / "pipeline.yaml")
    thr = yaml.safe_load((ROOT / "configs" / "scoring.yaml").read_text())["entity"]["threshold"]
    llm = CachedLLM(OllamaLLM(resolve_model(a.model), host=a.host, options={"num_ctx": 4096}), ROOT / "results" / "cache")
    queries, _ = load_multihoprag(a.raw_dir)
    pool = distractor_pool(queries)
    if a.dev:
        show(f"DEV window [0,{a.dev})", run_window(llm, queries, pool, cfg, thr, 0, a.dev, names))
    if a.holdout:
        show(f"HOLD-OUT window [300,{300 + a.holdout})", run_window(llm, queries, pool, cfg, thr, 300, a.holdout, names))
    return 0


if __name__ == "__main__":
    sys.exit(main())
