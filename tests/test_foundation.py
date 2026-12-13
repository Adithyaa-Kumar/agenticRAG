import json

from rsets.foundation import Check, overall, run_checks

CFG = {"expected_queries": 2556, "expected_corpus_docs": 609, "evidence_match_rate_min": 0.999, "evidence_dependent_pool_min": 300,
       "pipeline_dependent_frac_min": 0.3, "accuracy_with_evidence_min": 0.85, "closed_book_accuracy_max": 0.6,
       "distractor_only_none_min": 0.8, "scorer_error_rate_max": 0.05, "repeat_answer_agreement_min": 0.98}


def put(root, rel, obj):
    p = root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(obj))


def good(root):
    put(root, "manifests/resources_manifest.json", {"resources": {"multihoprag": {"verify": {"ok": True, "queries": 2556, "corpus_docs": 609},
        "files": [{"path": "a", "sha256": "x"}], "download_meta": {"revision": "r"}}}})
    put(root, "reports/p0_data_audit.json", {"evidence_match_rate": 1.0})
    put(root, "results/tables/p0_2_clean_accuracy.json", {"acc_with_evidence": 0.94, "acc_closed_book": 0.41, "evidence_dependent_n": 454})
    put(root, "results/tables/p0_3_pipeline_clean.json", {"acc_pipeline": 0.92, "acc_single_pass_same_queries": 0.93, "pipeline_evidence_dependent_frac": 0.5,
        "n": 150, "P_NONE_given_slice_distractors_only": 0.95, "P_NONE_given_slice_has_gold": 0.28})
    put(root, "results/tables/p0_2_scorer_audit_report.json", {"false_positive": {"errors": 0, "n_auto_cell": 40, "rate": 0.0, "wilson95": [0, 0.09]},
        "false_negative": {"errors": 1, "n_auto_cell": 40, "rate": 0.025, "wilson95": [0, 0.13]}})
    put(root, "results/tables/p0_3_determinism_qwen2.5_7b.json", {"answer_agreement": 1.0, "finding_agreement": 0.8, "full_agreement": 0.7, "n": 20,
        "reps": 3, "gpu_resident_fraction": 0.842, "digest": "abcdef0123456789"})


def test_all_pass(tmp_path):
    good(tmp_path)
    cs = run_checks(tmp_path, CFG, "qwen2.5:7b")
    assert overall(cs) == "PASS" and len(cs) == 8


def test_pending_when_artifacts_missing(tmp_path):
    cs = run_checks(tmp_path, CFG, "qwen2.5:7b")
    assert overall(cs) == "PENDING" and all(c.status == "PENDING" for c in cs)


def test_failures_are_detected(tmp_path):
    good(tmp_path)
    put(tmp_path, "results/tables/p0_3_determinism_qwen2.5_7b.json", {"answer_agreement": 0.9, "finding_agreement": 0.5, "full_agreement": 0.3,
        "n": 20, "reps": 3, "gpu_resident_fraction": 0.8, "digest": "d"})
    put(tmp_path, "results/tables/p0_2_scorer_audit_report.json", {"false_positive": {"errors": 5, "n_auto_cell": 40, "rate": 0.125, "wilson95": [0.05, 0.26]},
        "false_negative": {"errors": 0, "n_auto_cell": 40, "rate": 0.0, "wilson95": [0, 0.09]}})
    st = {c.name: c.status for c in run_checks(tmp_path, CFG, "qwen2.5:7b")}
    assert st["repeat_agreement"] == "FAIL" and st["scorer_validity"] == "FAIL" and st["dataset_manifest"] == "PASS"


def test_unhashed_manifest_fails(tmp_path):
    good(tmp_path)
    put(tmp_path, "manifests/resources_manifest.json", {"resources": {"multihoprag": {"verify": {"ok": True, "queries": 2556, "corpus_docs": 609},
        "files": [{"path": "a", "sha256": ""}], "download_meta": {"revision": "r"}}}})
    assert run_checks(tmp_path, CFG, "qwen2.5:7b")[0].status == "FAIL"


def test_overall_logic():
    assert overall([Check("a", "PASS", ""), Check("b", "PENDING", "")]) == "PENDING"
    assert overall([Check("a", "FAIL", ""), Check("b", "PENDING", "")]) == "FAIL"
