#!/usr/bin/env python3
"""Show the RAW model output (uncached) for specialists that returned NONE on gold-holding slices."""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.data import evidence_texts, load_multihoprag, query_id  # noqa: E402
from rsets.llm import OllamaLLM  # noqa: E402
from rsets.pipeline import article_key, assign_slices, distractor_pool, load_cfg  # noqa: E402
sys.path.insert(0, str(Path(__file__).parent))
from p0_prompt_probe import VARIANTS, spec_msgs  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--n", type=int, default=4)
    a = ap.parse_args()
    tag = resolve_model(a.model)
    llm = OllamaLLM(tag, host="http://127.0.0.1:11434", options={"num_ctx": 4096})
    cfg, _ = load_cfg(ROOT / "configs" / "pipeline.yaml")
    queries, _ = load_multihoprag(str(ROOT / "data" / "raw" / "multihoprag"))
    pool = distractor_pool(queries)
    inf = [q for q in queries if q.get("question_type") == "inference_query" and evidence_texts(q)][:60]
    shown = 0
    for q in inf:
        ev = [e for e in q["evidence_list"] if e.get("fact")]
        facts, arts = [e["fact"] for e in ev], [article_key(e) for e in ev]
        sl = assign_slices(query_id(q), facts, q["answer"], pool, cfg, gold_articles=arts)
        for s in sl:
            if not any(u.role == "gold" for u in s):
                continue
            texts = [u.text for u in s]
            g = llm.chat(spec_msgs(VARIANTS["entity"], q["query"], texts), max_tokens=cfg.finding_max_tokens)
            if g.text.strip().upper().startswith("NONE") or not g.text.strip():
                print("\nQ:", q["query"][:140], "\nGOLD:", q["answer"])
                for t in texts: print("   -", t[:150])
                print("RAW:", repr(g.text), "| completion_tokens:", g.completion_tokens, "| prompt_tokens:", g.prompt_tokens)
                shown += 1
                break
        if shown >= a.n:
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
