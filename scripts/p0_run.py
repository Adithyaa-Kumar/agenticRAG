#!/usr/bin/env python3
"""P0.6-P0.7: exhaustive repair-set enumeration for every bundle, uncached label-stability retest, metrics, and the GO / NO-GO decision."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import scale_bench, model_slug, resolve_model  # noqa: E402
from rsets.foundation import overall, run_checks  # noqa: E402
from rsets.llm import CachedLLM, OllamaLLM  # noqa: E402
from rsets.phase0 import compute_metrics, decide, render_report  # noqa: E402
from rsets.pipeline import PIPELINE_VERSION, load_cfg  # noqa: E402
from rsets.repair_sets import analyze, enumerate_bundle  # noqa: E402
from rsets.scoring import SCORER_VERSION  # noqa: E402

ANALYSIS_KEYS = ("status", "regime", "minimal_sets", "loo_blame", "loo_success", "monotone_violation")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT, timeout=10).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def bhash(b: dict) -> str:
    return hashlib.sha256(json.dumps(b, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="primary")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--scale", default="pilot")
    ap.add_argument("--num-ctx", type=int, default=4096)
    ap.add_argument("--retest-n", type=int, default=0)
    ap.add_argument("--skip-foundation-check", action="store_true", help="dev/test only; stamped into the report")
    a = ap.parse_args()

    bench = scale_bench(yaml.safe_load((ROOT / "configs" / "bench.yaml").read_text()), a.scale)
    gates = yaml.safe_load((ROOT / "configs" / "gates" / "phase0.yaml").read_text())
    found = yaml.safe_load((ROOT / "configs" / "gates" / "foundation.yaml").read_text())
    thr = yaml.safe_load((ROOT / "configs" / "scoring.yaml").read_text())["entity"]["threshold"]
    cfg, _ = load_cfg(ROOT / "configs" / "pipeline.yaml")
    tiers, tag = bench["tiers"], resolve_model(a.model)
    slug = model_slug(tag)
    retest_n = a.retest_n or bench["scales"][a.scale]["retest_n"]

    foundation = "SKIPPED (dev/test)"
    if not a.skip_foundation_check:
        checks = run_checks(ROOT, found, slug)
        foundation = overall(checks)
        if foundation != "PASS":
            for c in checks:
                print(f"[{c.status:<7}] {c.name:<24} {c.detail}")
            print(f"\nBLOCKED: foundation gate for {tag} is {foundation}. Run: python scripts\\run_foundation.py --model {a.model}")
            return 2

    bundles_p = ROOT / "data" / "processed" / f"bundles_{slug}_{a.scale}.jsonl"
    build_p = ROOT / "reports" / f"p0_bundles_{slug}_{a.scale}.json"
    if not bundles_p.exists() or not build_p.exists():
        print(f"[FAIL] bundles missing -> python scripts\\p0_build_bundles.py --model {a.model} --scale {a.scale}")
        return 2
    bundles = [json.loads(l) for l in bundles_p.read_text(encoding="utf-8").splitlines() if l.strip()]
    build = json.loads(build_p.read_text(encoding="utf-8"))
    if build.get("pipeline_version") != PIPELINE_VERSION or build.get("scorer_version") != SCORER_VERSION:
        print("[FAIL] bundles were built by older code (pipeline/scorer version mismatch) -> rebuild with p0_build_bundles.py")
        return 2

    inner = OllamaLLM(tag, host=a.host, options={"num_ctx": a.num_ctx})
    try:
        ok = inner.has_model()
    except Exception as e:
        print(f"[FAIL] Ollama not reachable: {e!r}")
        return 2
    if not ok:
        print(f"[FAIL] model missing -> ollama pull {tag}")
        return 2
    llm = CachedLLM(inner, ROOT / "results" / "cache")

    enum_p = ROOT / "results" / "tables" / f"p0_enum_{slug}_{a.scale}.jsonl"
    done = {}
    if enum_p.exists():
        for line in enum_p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("pipeline_version") == PIPELINE_VERSION and r.get("scorer_version") == SCORER_VERSION:
                    done[r["bundle_id"]] = r
    byid = {b["bundle_id"]: bhash(b) for b in bundles}
    done = {k: v for k, v in done.items() if byid.get(k) == v.get("bundle_hash")}   # a rebuilt bundle with the same id is never reused
    todo = [b for b in bundles if b["bundle_id"] not in done]
    print(f"{len(bundles)} bundles ({len(done)} already enumerated, {len(todo)} to run)", flush=True)
    t0 = time.perf_counter()
    enum_p.parent.mkdir(parents=True, exist_ok=True)
    with enum_p.open("w", encoding="utf-8") as f:
        for r in done.values():
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        for i, b in enumerate(todo, 1):
            out = enumerate_bundle(llm, b, cfg, thr, bench["max_fault_units"])
            row = {"bundle_id": b["bundle_id"], "qid": b["qid"], "tier": b["tier"], "gold": b["gold"], "fault_units": b["fault_units"],
                   "bundle_hash": bhash(b), "pipeline_version": PIPELINE_VERSION, "scorer_version": SCORER_VERSION, **analyze(out, b["fault_units"]), "outcomes": out}
            done[b["bundle_id"]] = row
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            if i % 10 == 0 or i == len(todo):
                el = time.perf_counter() - t0
                print(f"  {i}/{len(todo)}  {el:.0f}s  eta {el / i * (len(todo) - i):.0f}s  cache hits={llm.hits} misses={llm.misses}", flush=True)
    rows = [done[b["bundle_id"]] for b in bundles]

    rt_p = ROOT / "results" / "tables" / f"p0_retest_{slug}_{a.scale}.json"
    retest = json.loads(rt_p.read_text(encoding="utf-8")) if rt_p.exists() else {}
    if retest.get("n_requested") != retest_n or retest.get("pipeline_version") != PIPELINE_VERSION:
        by_id = {b["bundle_id"]: b for b in bundles}
        pick = sorted(r["bundle_id"] for r in rows if r["status"] == "failed")[:retest_n]
        agree, detail = 0, []
        print(f"label-stability retest on {len(pick)} failed bundles (uncached) ...", flush=True)
        for bid in pick:
            b = by_id[bid]
            again = analyze(enumerate_bundle(inner, b, cfg, thr, bench["max_fault_units"]), b["fault_units"])
            same = again["status"] == done[bid]["status"] and again.get("minimal_sets") == done[bid].get("minimal_sets")
            agree += same
            detail.append({"bundle_id": bid, "same": same, "first": done[bid].get("minimal_sets"), "again": again.get("minimal_sets")})
        retest = {"n": len(pick), "agree": agree, "n_requested": retest_n, "pipeline_version": PIPELINE_VERSION, "detail": detail}
        rt_p.write_text(json.dumps(retest, indent=2))

    metrics = compute_metrics(rows, build, retest, tiers)
    decision = decide(metrics, gates, tiers)
    env = {"model": tag, "scale": a.scale, "digest": inner.digest(), "ollama_version": inner.version(), "git_commit": git_commit(),
           "pipeline_version": PIPELINE_VERSION, "scorer_version": SCORER_VERSION, "foundation_gate": foundation,
           "config_hashes": {n: sha(ROOT / "configs" / n) for n in ("bench.yaml", "pipeline.yaml", "scoring.yaml", "gates/phase0.yaml")},
           "bundles": build["n_bundles"], "queries": build["n_kept"], "tagger": build.get("tagger"), "nli": build.get("nli")}
    rep_dir = ROOT / "reports"
    rep_dir.mkdir(exist_ok=True)
    (rep_dir / f"phase0_decision_{slug}_{a.scale}.json").write_text(json.dumps({"decision": decision, "metrics": metrics, "env": env}, indent=2))
    (rep_dir / "PHASE0_REPORT.md").write_text(render_report(metrics, decision, build, env, tiers), encoding="utf-8")
    (ROOT / "manifests").mkdir(exist_ok=True)
    (ROOT / "manifests" / f"p0_run_{slug}_{a.scale}.json").write_text(json.dumps(env, indent=2))

    print("\ntier  bundles  valid  failed  absorbed  yield   ambiguity  LOO-success  regimes")
    for t in tiers:
        m = metrics["tiers"][t]
        print(f"{t:<5} {m['n']:>7} {m['valid']:>6} {m['failed']:>7} {m['absorbed']:>9}  {str(m['yield']):<7} {str(m['ambiguity']):<10} {str(m['loo_success']):<12} {m['regimes']}")
    print(f"\nbase-fail {metrics['base_fail_rate']} | paraphrase-valid {metrics['paraphrase_valid_rate']} | label-stability {metrics['label_stability']} (n={metrics['retest_n']}) | "
          f"monotonicity-violations {metrics['monotone_violation_rate']} | leaks {metrics['leak_violations']}")
    print("\nGATE CHECKS")
    for k, v in decision["checks"].items():
        print(f"  [{'ok' if v['ok'] else ('--' if v['ok'] is None else 'NO')}] {k}: {v['value']} (need {v['need']})")
    print(f"\nPHASE 0 DECISION: {decision['decision']}")
    for r in decision["reasons"] + [f"note: {n}" for n in decision.get("notes", [])]:
        print(f"  - {r}")
    print("report -> reports/PHASE0_REPORT.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
