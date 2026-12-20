import json

from rsets.foundation import Check, overall, run_checks
from rsets.pipeline import PIPELINE_VERSION
from rsets.scoring import SCORER_VERSION

CFG = {"expected_queries": 2556, "expected_corpus_docs": 609, "evidence_match_rate_min": 0.999, "evidence_dependent_pool_min": 300,
       "pipeline_dependent_frac_min": 0.3, "accuracy_with_evidence_min": 0.85, "closed_book_accuracy_max": 0.6,
       "distractor_only_none_min": 0.8, "scorer_error_rate_max": 0.05, "scorer_ambiguous_frac_max": 0.01,
       "repeat_answer_agreement_min": 0.98, "repeat_min_queries": 100}
S = "qwen2.5_7b"


def put(root, rel, obj):
    p = root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(obj))


def good(root):
    put(root, "manifests/resources_manifest.json", {"resources": {"multihoprag": {"verify": {"ok": True, "queries": 2556, "corpus_docs": 609},
        "files": [{"path": "a", "sha256": "x"}], "download_meta": {"revision": "r"}}}})
    put(root, "reports/p0_data_audit.json", {"evidence_match_rate": 1.0})
    put(root, f"results/tables/p0_2_clean_accuracy_{S}.json", {"acc_with_evidence": 0.99, "acc_closed_book": 0.41, "evidence_dependent_n": 479, "n": 816, "scorer_version": SCORER_VERSION})
    put(root, f"results/tables/p0_3_pipeline_clean_{S}.json", {"acc_pipeline": 0.97, "acc_single_pass_same_queries": 0.99, "pipeline_evidence_dependent_frac": 0.55,
        "n": 300, "P_NONE_given_slice_distractors_only": 0.95, "P_NONE_given_slice_has_gold": 0.28,
        "scorer_version": SCORER_VERSION, "pipeline_version": PIPELINE_VERSION})
    put(root, f"results/tables/scorer_review_{S}.json", {"scorer_version": SCORER_VERSION, "unlabeled_pairs": [], "pairs_reviewed": 57, "rows_total_judgements": 1632,
        "ambiguous_rows_auto_correct": 0, "ambiguous_rows_auto_incorrect": 3,
        "false_positive": {"errors": 0, "n_auto_cell": 1145, "rate": 0.0, "wilson95": [0, 0.003]},
        "false_negative": {"errors": 0, "n_auto_cell": 487, "rate": 0.0, "wilson95": [0, 0.008]}})
    put(root, f"results/tables/p0_3_determinism_{S}.json", {"answer_agreement": 1.0, "finding_agreement": 0.8, "full_agreement": 0.7, "n": 100,
        "reps": 3, "gpu_resident_fraction": 0.842, "digest": "abcdef0123456789", "answer_disagreement_wilson95": [0, 0.04], "pipeline_version": PIPELINE_VERSION})


def test_all_pass(tmp_path):
    good(tmp_path)
    cs = run_checks(tmp_path, CFG, S)
    assert overall(cs) == "PASS" and len(cs) == 9


def test_pending_when_artifacts_missing(tmp_path):
    cs = run_checks(tmp_path, CFG, S)
    assert overall(cs) == "PENDING" and all(c.status == "PENDING" for c in cs)


def test_scorer_failures(tmp_path):
    good(tmp_path)
    p = tmp_path / "results/tables" / f"scorer_review_{S}.json"
    r = json.loads(p.read_text()); r["unlabeled_pairs"] = [["a", "b"]]; p.write_text(json.dumps(r))
    assert {c.name: c.status for c in run_checks(tmp_path, CFG, S)}["scorer_validity"] == "FAIL"
    r["unlabeled_pairs"] = []; r["false_positive"]["rate"] = 0.2; p.write_text(json.dumps(r))
    assert {c.name: c.status for c in run_checks(tmp_path, CFG, S)}["scorer_validity"] == "FAIL"
    r["false_positive"]["rate"] = 0.0; r["ambiguous_rows_auto_incorrect"] = 100; p.write_text(json.dumps(r))
    assert {c.name: c.status for c in run_checks(tmp_path, CFG, S)}["scorer_validity"] == "FAIL"


def test_determinism_power_and_threshold(tmp_path):
    good(tmp_path)
    p = tmp_path / "results/tables" / f"p0_3_determinism_{S}.json"
    d = json.loads(p.read_text()); d["n"] = 20; p.write_text(json.dumps(d))
    assert {c.name: c.status for c in run_checks(tmp_path, CFG, S)}["repeat_agreement"] == "PENDING"     # underpowered, not a pass
    d["n"] = 100; d["answer_agreement"] = 0.9; p.write_text(json.dumps(d))
    assert {c.name: c.status for c in run_checks(tmp_path, CFG, S)}["repeat_agreement"] == "FAIL"


def test_unhashed_manifest_fails(tmp_path):
    good(tmp_path)
    put(tmp_path, "manifests/resources_manifest.json", {"resources": {"multihoprag": {"verify": {"ok": True, "queries": 2556, "corpus_docs": 609},
        "files": [{"path": "a", "sha256": ""}], "download_meta": {"revision": "r"}}}})
    assert run_checks(tmp_path, CFG, S)[0].status == "FAIL"


def test_overall_logic():
    assert overall([Check("a", "PASS", ""), Check("b", "PENDING", "")]) == "PENDING"
    assert overall([Check("a", "FAIL", ""), Check("b", "PENDING", "")]) == "FAIL"


def test_stale_artifacts_are_rejected(tmp_path):
    good(tmp_path)
    p = tmp_path / "results/tables" / f"p0_3_pipeline_clean_{S}.json"
    d = json.loads(p.read_text()); d["pipeline_version"] = PIPELINE_VERSION - 1; p.write_text(json.dumps(d))
    st = {c.name: c for c in run_checks(tmp_path, CFG, S)}
    assert st["artifacts_fresh"].status == "FAIL" and "pipeline_version" in st["artifacts_fresh"].detail
