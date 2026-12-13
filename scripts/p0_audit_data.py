#!/usr/bin/env python3
"""P0.1: audit MultiHop-RAG schema, evidence-to-corpus matching and natural near-duplicate redundancy."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.audit import summarize  # noqa: E402
from rsets.data import load_multihoprag  # noqa: E402


def main() -> int:
    queries, corpus = load_multihoprag(ROOT / "data" / "raw" / "multihoprag")
    ev = next((q["evidence_list"][0] for q in queries if q.get("evidence_list")), {})
    print("query keys   :", sorted(queries[0]))
    print("evidence keys:", sorted(ev))
    print("corpus keys  :", sorted(corpus[0]))
    res = summarize(queries, corpus)
    out = ROOT / "reports" / "p0_data_audit.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(res, indent=2))
    print(f"\nqueries={res['n_queries']}  corpus docs={res['n_corpus_docs']}  types={res['question_types']}")
    print(f"evidence per query: {res['evidence_per_query']}")
    print(f"evidence matched to corpus: {res['evidence_matched_to_corpus']}/{res['evidence_items']} ({res['evidence_match_rate']})")
    print(f"mean distinct sources per query: {res['distinct_sources_per_query_mean']}")
    print("\nthr   clusters  docs_in_multi  largest  any_redundant  all_redundant   (fractions are over queries with matched evidence)")
    for thr, r in res["by_threshold"].items():
        print(f"{thr:<5} {r['clusters']:>8}  {r['docs_in_multi_doc_clusters']:>13}  {r['largest_cluster']:>7}  "
              f"{r['frac_queries_any_evidence_doc_redundant']:>13}  {r['frac_queries_all_evidence_docs_redundant']:>13}")
    print(f"\ndetails -> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
