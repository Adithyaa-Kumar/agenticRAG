"""Foundation gate: aggregate evidence about data, model, scorer and pipeline into PASS / FAIL / PENDING checks."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class Check:
    name: str
    status: str   # PASS | FAIL | PENDING
    detail: str


def _load(p: Path) -> Optional[dict]:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _pending(name: str, what: str) -> Check:
    return Check(name, "PENDING", f"missing: {what}")


def check_dataset_manifest(root: Path, c: dict) -> Check:
    m = _load(root / "manifests" / "resources_manifest.json")
    if m is None:
        return _pending("dataset_manifest", "manifests/resources_manifest.json (run setup_resources.py verify)")
    r = m.get("resources", {}).get("multihoprag", {})
    v, bad = r.get("verify", {}), []
    if not v.get("ok"):
        bad.append("verify not ok")
    if v.get("queries") != c["expected_queries"] or v.get("corpus_docs") != c["expected_corpus_docs"]:
        bad.append(f"counts {v.get('queries')}/{v.get('corpus_docs')}")
    files = r.get("files", [])
    if not files or any(not f.get("sha256") for f in files):
        bad.append("missing sha256 (run setup_resources.py verify without --no-hash)")
    if not r.get("download_meta", {}).get("revision"):
        bad.append("no pinned HF revision")
    return Check("dataset_manifest", "FAIL" if bad else "PASS", "; ".join(bad) or f"{v['queries']} queries, {v['corpus_docs']} docs, hashed, revision pinned")


def check_dataset_matching(root: Path, c: dict) -> Check:
    a = _load(root / "reports" / "p0_data_audit.json")
    if a is None:
        return _pending("evidence_matching", "reports/p0_data_audit.json")
    r = a.get("evidence_match_rate") or 0
    return Check("evidence_matching", "PASS" if r >= c["evidence_match_rate_min"] else "FAIL", f"match rate {r}")


def check_capability(root: Path, c: dict) -> list[Check]:
    p2 = _load(root / "results" / "tables" / "p0_2_clean_accuracy.json")
    p3 = _load(root / "results" / "tables" / "p0_3_pipeline_clean.json")
    out = []
    if p2 is None:
        out.append(_pending("single_pass_capability", "p0_2_clean_accuracy.json"))
    else:
        ok = p2["acc_with_evidence"] >= c["accuracy_with_evidence_min"] and p2["acc_closed_book"] <= c["closed_book_accuracy_max"]
        out.append(Check("single_pass_capability", "PASS" if ok else "FAIL",
                         f"with evidence {p2['acc_with_evidence']}, closed-book {p2['acc_closed_book']}"))
        pool = p2["evidence_dependent_n"]
        out.append(Check("evidence_dependent_pool", "PASS" if pool >= c["evidence_dependent_pool_min"] else "FAIL", f"{pool} queries (single-pass)"))
    if p3 is None:
        out.append(_pending("pipeline_capability", "p0_3_pipeline_clean.json"))
    else:
        ok = p3["acc_pipeline"] >= c["accuracy_with_evidence_min"] and p3["pipeline_evidence_dependent_frac"] >= c["pipeline_dependent_frac_min"]
        out.append(Check("pipeline_capability", "PASS" if ok else "FAIL",
                         f"accuracy {p3['acc_pipeline']} (single-pass same queries {p3['acc_single_pass_same_queries']}), dependent frac {p3['pipeline_evidence_dependent_frac']}, n={p3['n']}"))
        n = p3["P_NONE_given_slice_distractors_only"]
        out.append(Check("specialist_relevance", "PASS" if n is not None and n >= c["distractor_only_none_min"] else "FAIL",
                         f"P(NONE | distractors only)={n}, P(NONE | slice has gold)={p3['P_NONE_given_slice_has_gold']}"))
    return out


def check_scorer(root: Path, c: dict) -> Check:
    r = _load(root / "results" / "tables" / "p0_2_scorer_audit_report.json")
    if r is None:
        return _pending("scorer_validity", "blind audit (scripts/p0_scorer_audit.py make, label, score)")
    fp, fn = r["false_positive"], r["false_negative"]
    ok = (fp["rate"] or 0) <= c["scorer_error_rate_max"] and (fn["rate"] or 0) <= c["scorer_error_rate_max"]
    return Check("scorer_validity", "PASS" if ok else "FAIL", f"FP {fp['errors']}/{fp['n_auto_cell']} (wilson {fp['wilson95']}), FN {fn['errors']}/{fn['n_auto_cell']} (wilson {fn['wilson95']})")


def check_determinism(root: Path, c: dict, tag: str) -> Check:
    name = re.sub(r"[^A-Za-z0-9._-]", "_", tag)
    r = _load(root / "results" / "tables" / f"p0_3_determinism_{name}.json")
    if r is None:
        return _pending("repeat_agreement", f"p0_3_determinism_{name}.json (scripts/p0_determinism.py)")
    ok = r["answer_agreement"] >= c["repeat_answer_agreement_min"]
    return Check("repeat_agreement", "PASS" if ok else "FAIL",
                 f"answers {r['answer_agreement']}, findings {r['finding_agreement']}, whole pipeline {r['full_agreement']} "
                 f"(n={r['n']}, reps={r['reps']}, gpu fraction {r['gpu_resident_fraction']}, digest {str(r['digest'])[:12]})")


def overall(checks: list[Check]) -> str:
    if any(c.status == "FAIL" for c in checks):
        return "FAIL"
    return "PENDING" if any(c.status == "PENDING" for c in checks) else "PASS"


def run_checks(root: Path, cfg: dict, primary_tag: str) -> list[Check]:
    return [check_dataset_manifest(root, cfg), check_dataset_matching(root, cfg), *check_capability(root, cfg),
            check_scorer(root, cfg), check_determinism(root, cfg, primary_tag)]
