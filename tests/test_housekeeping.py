import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("hk", Path(__file__).resolve().parents[1] / "scripts" / "housekeeping.py")
hk = importlib.util.module_from_spec(spec); spec.loader.exec_module(hk)


def test_plan_apply_restore_respects_protected_paths(tmp_path):
    root = tmp_path / "rag"
    for p in ["scripts/p0_raw_probe.py", "scripts/keep.py", "data/raw/x.zip", "reports/old.bak", "a.zip", "src/__pycache__/m.pyc", "src/z.py.bak", "notes/n.md"]:
        f = root / p; f.parent.mkdir(parents=True, exist_ok=True); f.write_text("x")
    pl = hk.plan(root)
    moved = {p.relative_to(root).as_posix() for p, _ in pl["move"]}
    assert moved == {"a.zip", "scripts/p0_raw_probe.py", "src/z.py.bak"}               # protected raw data / reports / notes untouched
    assert [c.name for c in pl["caches"]] == ["__pycache__"]
    arch = hk.apply(root, pl, "t1")
    assert (arch / "MANIFEST.txt").exists() and not (root / "a.zip").exists() and (root / "scripts/keep.py").exists() and (root / "data/raw/x.zip").exists()
    assert not (root / "src/__pycache__").exists()
    assert hk.restore(root, "t1") == 3 and (root / "a.zip").exists()
