#!/usr/bin/env python3
"""Where does each baseline fail? Exact-match rate by tier and by the size of the smallest true repair set (1 = a single restoration suffices,
>=2 = joint repair needed), plus how often the true family has several alternatives. Reads the per-bundle Phase 1 scores only."""
import argparse, json, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rsets.config import model_slug, resolve_model  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--model", default="primary"); ap.add_argument("--scale", default="pilot"); a = ap.parse_args()
p = ROOT / "results" / "tables" / f"p1_baselines_{model_slug(resolve_model(a.model))}_{a.scale}.jsonl"
rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
g = defaultdict(list)
shape = defaultdict(int)
for r in rows:
    k = min(len(s) for s in r["truth"])
    g[(r["method"], r["tier"], f"min_set_size={min(k, 2)}{'+' if k >= 2 else ''}")].append(r["exact"])
    if r["method"] == "loo_restore":
        shape[(r["tier"], f"min_size={min(k, 2)}{'+' if k >= 2 else ''}", "alternatives" if len(r["truth"]) > 1 else "single_family")] += 1
print("TRUE-FAMILY SHAPE (failed bundles)")
for k in sorted(shape): print("  ", k, shape[k])
print("\nEXACT MATCH by method / tier / smallest true repair set")
for k in sorted(g): print(f"  {k[0]:14} {k[1]}  {k[2]:16} {sum(g[k])/len(g[k]):.2f}  (n={len(g[k])})")
