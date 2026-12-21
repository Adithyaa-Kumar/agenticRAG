"""End-to-end through the real scripts: build bundles -> enumerate -> decide, against a local HTTP server that simulates Ollama.
Software validation only (simulated majority-vote pipeline); these numbers are NOT LLM results."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from sim_world import make_world, start_server

from rsets.data import query_id

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def project(tmp_path):
    for d in ("src", "scripts", "configs"):
        shutil.copytree(ROOT / d, tmp_path / d, ignore=shutil.ignore_patterns("__pycache__"))
    world = make_world(40)
    raw = tmp_path / "raw"; raw.mkdir()
    (raw / "MultiHopRAG.json").write_text(json.dumps(world)); (raw / "corpus.json").write_text("[]")
    tab = tmp_path / "results" / "tables"; tab.mkdir(parents=True)
    with (tab / "p0_2_rows_sim.jsonl").open("w") as f:
        for q in world:
            f.write(json.dumps({"qid": query_id(q), "gold": q["answer"], "pred_closed": "Nobody Corp", "pred_evidence": q["answer"]}) + "\n")
    server, host = start_server()
    yield tmp_path, raw, host
    server.shutdown()


def run(proj, *args):
    root, _, _ = proj
    env = dict(os.environ, RSETS_STUB="1", PYTHONPATH=str(root / "src"))
    return subprocess.run([sys.executable, *args], cwd=root, env=env, capture_output=True, text=True, timeout=600)


def test_full_chain_reaches_go_and_resumes(project):
    root, raw, host = project
    b = run(project, "scripts/p0_build_bundles.py", "--model", "sim", "--host", host, "--raw-dir", str(raw), "--scale", "pilot", "--n-queries", "30")
    assert b.returncode == 0, b.stdout + b.stderr
    rep = json.loads((root / "reports" / "p0_bundles_sim_pilot.json").read_text())
    assert rep["n_kept"] == 30 and rep["n_bundles"] == 90 and rep["leak_violations"] == 0 and rep["pairs_valid"] == rep["pairs_attempted"] == 60

    r = run(project, "scripts/p0_run.py", "--model", "sim", "--host", host, "--scale", "pilot", "--skip-foundation-check", "--retest-n", "12")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PHASE 0 DECISION: GO" in r.stdout, r.stdout
    rows = [json.loads(x) for x in (root / "results" / "tables" / "p0_enum_sim_pilot.jsonl").read_text().splitlines()]
    assert len(rows) == 90
    assert all(x["status"] == "failed" and x["regime"] == "multiple" and len(x["minimal_sets"]) == 3 for x in rows if x["tier"] == "D2")
    assert all(x["regime"] == "unique_singleton" and x["loo_success"] for x in rows if x["tier"] == "D0")

    again = run(project, "scripts/run_phase0.py", "--model", "sim", "--host", host, "--raw-dir", str(raw), "--skip-foundation-check")
    assert again.returncode == 0, again.stdout + again.stderr
    assert "[skip] bundles exist" in again.stdout and "0 to run" in again.stdout and "PHASE 0 DECISION: GO" in again.stdout


def test_blocked_without_foundation(project):
    root, raw, host = project
    r = run(project, "scripts/p0_run.py", "--model", "sim", "--host", host, "--scale", "pilot")
    assert r.returncode == 2 and "BLOCKED" in r.stdout