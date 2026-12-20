#!/usr/bin/env python3
"""Print the actual evidence each specialist saw for failed queries (no LLM calls)."""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.data import evidence_texts, load_multihoprag, query_id  # noqa: E402
from rsets.pipeline import article_key, assign_slices, distractor_pool, load_cfg  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--raw-dir", default=str(ROOT / "data" / "raw" / "multihoprag"))
    ap.add_argument("--n", type=int, default=5)
    a = ap.parse_args()
    slug = model_slug(resolve_model(a.model))
    rows = [json.loads(l) for l in (ROOT / "results" / "tables" / f"p0_3_rows_{slug}.jsonl").read_text(encoding="utf-8").splitlines()]
    bad = {r["qid"]: r for r in rows if not r["correct_pipeline"]}
    cfg, _ = load_cfg(ROOT / "configs" / "pipeline.yaml")
    queries, _ = load_multihoprag(a.raw_dir)
    pool = distractor_pool(queries)
    shown = 0
    for q in queries:
        qid = query_id(q)
        if qid not in bad:
            continue
        ev = [e for e in q["evidence_list"] if e.get("fact")]
        facts, arts = [e["fact"] for e in ev], [article_key(e) for e in ev]
        sl = assign_slices(qid, facts, q["answer"], pool, cfg, gold_articles=arts)
        r = bad[qid]
        print(f"\n=== Q: {q['query']}\n    GOLD: {q['answer']} | pipeline answer: {r['answer']} | #gold facts: {len(facts)}")
        for i, (s, f) in enumerate(zip(sl, r["findings"]), 1):
            print(f"  specialist {i} -> finding: {f[:100]}")
            for u in s:
                print(f"      [{u.role[:4]}] {u.text[:230]}")
        shown += 1
        if shown >= a.n:
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
