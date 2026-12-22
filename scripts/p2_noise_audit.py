#!/usr/bin/env python3
"""Re-run (UNCACHED) every state of the non-monotone failed bundles and report how many violations of monotone repair are reproducible.
Needs Ollama. ~64 states x 4 calls per D3 bundle; use --max-bundles to bound the time."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402
from rsets.llm import OllamaLLM  # noqa: E402
from rsets.noise import audit, table  # noqa: E402
from rsets.pipeline import load_cfg  # noqa: E402
from rsets.repair_sets import enumerate_bundle  # noqa: E402
from rsets.search import is_monotone  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--scale", default="stress")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--max-bundles", type=int, default=12)
    a = ap.parse_args()
    tag = resolve_model(a.model)
    slug = model_slug(tag)
    rows = [json.loads(l) for l in (ROOT / "results" / "tables" / f"p0_enum_{slug}_{a.scale}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    bundles = {b["bundle_id"]: b for b in (json.loads(l) for l in (ROOT / "data" / "processed" / f"bundles_{slug}_{a.scale}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}
    todo = [r for r in rows if r["status"] == "failed" and not is_monotone(table(r["outcomes"]))]
    todo = sorted(todo, key=lambda r: r["bundle_id"])[: a.max_bundles]
    cfg, _ = load_cfg(ROOT / "configs" / "pipeline.yaml")
    thr = yaml.safe_load((ROOT / "configs" / "scoring.yaml").read_text())["entity"]["threshold"]
    bench = yaml.safe_load((ROOT / "configs" / "bench.yaml").read_text())
    llm = OllamaLLM(tag, host=a.host, options={"num_ctx": 4096})
    if not llm.has_model():
        print(f"[FAIL] Ollama/model not available: ollama pull {tag}")
        return 2
    out, t0 = [], time.perf_counter()
    for i, r in enumerate(todo, 1):
        b = bundles[r["bundle_id"]]
        reruns = [enumerate_bundle(llm, b, cfg, thr, bench["max_fault_units"]) for _ in range(a.repeats)]
        res = {"bundle_id": r["bundle_id"], "tier": r["tier"], **audit(r["outcomes"], reruns)}
        out.append(res)
        print(f"  {i}/{len(todo)} {r['bundle_id']} flips={['%.3f' % x for x in res['state_flip_rate']]} violations {res['n_violations_first']} reproduced={['%.2f' % x for x in res['violation_reproduced']]} "
              f"still_nonmonotone={res['still_nonmonotone']}  {time.perf_counter() - t0:.0f}s", flush=True)
    n = len(out) * a.repeats
    flat = lambda k: [x for o in out for x in o[k]]
    print("\n# NOISE AUDIT (uncached reruns of non-monotone failed bundles)\n")
    print(f"bundles audited: {len(out)} x {a.repeats} rerun(s)")
    if out:
        print(f"mean state flip rate vs first run: {sum(flat('state_flip_rate')) / n:.3f}")
        print(f"mean share of first-run violations reproduced: {sum(flat('violation_reproduced')) / n:.2f}")
        print(f"reruns still non-monotone: {sum(flat('still_nonmonotone'))}/{n}")
        print(f"reruns with identical minimal-set family: {sum(flat('same_minimal_sets'))}/{n}")
    p = ROOT / "results" / "tables" / f"p2_noise_audit_{slug}_{a.scale}.json"
    p.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"-> {p.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
