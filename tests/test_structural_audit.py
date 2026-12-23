import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("sa", Path(__file__).resolve().parents[1] / "scripts" / "structural_audit.py")
sa = importlib.util.module_from_spec(spec); spec.loader.exec_module(sa)


def row(units, minimal, status="failed", loo=False):
    return {"status": status, "fault_units": [f"q:h{h}" for h in units], "minimal_sets": [[f"q:h{h}" for h in s] for s in minimal], "loo_success": loo}


def test_audit_scores_structure_predictors_and_skips_non_failed():
    rows = [row([1, 3], [[3]]), row([1, 3], [[3]]), row([1, 3], [[1, 3]]), row([1, 2], [[1], [2]]), row([1, 2], [[1]], status="absorbed")]
    r = sa.audit(rows)
    assert r["1+3"]["last_hop"] == (2 / 3, 3) and r["1+3"]["all_faults"] == (1 / 3, 3)
    assert r["1+2"]["all_singletons"] == (1.0, 1) and r["1+2"]["last_hop"] == (0.0, 1)
    assert r["POOLED"]["last_hop"][1] == 4
