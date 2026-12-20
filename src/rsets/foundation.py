"""Foundation gate: aggregate evidence about data, model, scorer and pipeline into PASS / FAIL / PENDING checks (per model)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from rsets.pipeline import PIPELINE_VERSION
from rsets.scoring import SCORER_VERSION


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


def T(root: Path, name: str) -> Path:
    return root / "results" / "tables" / name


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
        return _pending("evidence_matching", "reports/p0_data_audit.json (scripts/p0_audit_data.py)")
    r = a.get("evidence_match_rate") or 0
    return Check("evidence_matching", "PASS" if r >= c["evidence_match_rate_min"] else "FAIL", f"match rate {r}")


def check_capability(root: Path, c: dict, slug: str) -> list[Check]:
    p2, p3 = _load(T(root, f"p0_2_clean_accuracy_{slug}.json")), _load(T(root, f"p0_3_pipeline_clean_{slug}.json"))
    out = []
    if p2 is None:
        out.append(_pending("single_pass_capability", f"p0_2_clean_accuracy_{slug}.json"))
    else:
        ok = p2["acc_with_evidence"] >= c["accuracy_with_evidence_min"] and p2["acc_closed_book"] <= c["closed_book_accuracy_max"]
        out.append(Check("single_pass_capability", "PASS" if ok else "FAIL",
                         f"with evidence {p2['acc_with_evidence']}, closed-book {p2['acc_closed_book']}, n={p2['n']}, scorer v{p2.get('scorer_version')}"))
        pool = p2["evidence_dependent_n"]
        out.append(Check("evidence_dependent_pool", "PASS" if pool >= c["evidence_dependent_pool_min"] else "FAIL", f"{pool} queries (single-pass)"))
    if p3 is None:
        out.append(_pending("pipeline_capability", f"p0_3_pipeline_clean_{slug}.json"))
    else:
        ok = p3["acc_pipeline"] >= c["accuracy_with_evidence_min"] and p3["pipeline_evidence_dependent_frac"] >= c["pipeline_dependent_frac_min"]
        out.append(Check("pipeline_capability", "PASS" if ok else "FAIL",
                         f"accuracy {p3['acc_pipeline']} (single-pass same queries {p3['acc_single_pass_same_queries']}), dependent frac {p3['pipeline_evidence_dependent_frac']}, n={p3['n']}"))
        g = p3["P_NONE_given_slice_has_gold"]
        out.append(Check("specialist_engagement", "PASS" if g is not None and g <= c["gold_none_max"] else "FAIL",
                         f"P(NONE | slice has gold)={g} (max {c['gold_none_max']}); P(NONE | distractors only)={p3['P_NONE_given_slice_distractors_only']} (reported, not gated: v4 specialists never refuse, the arbiter filters)"))
    return out


def check_scorer(root: Path, c: dict, slug: str) -> Check:
    r = _load(T(root, f"scorer_review_{slug}.json"))
    if r is None:
        return _pending("scorer_validity", f"scorer_review_{slug}.json (scripts/p0_scorer_review.py)")
    if r["unlabeled_pairs"]:
        return Check("scorer_validity", "FAIL", f"{len(r['unlabeled_pairs'])} unlabeled (gold, prediction) pairs; label them in scorer_review_ledger.csv")
    fp, fn = r["false_positive"], r["false_negative"]
    amb = (r["ambiguous_rows_auto_correct"] + r["ambiguous_rows_auto_incorrect"]) / max(1, r["rows_total_judgements"])
    ok = (fp["rate"] or 0) <= c["scorer_error_rate_max"] and (fn["rate"] or 0) <= c["scorer_error_rate_max"] and amb <= c["scorer_ambiguous_frac_max"]
    return Check("scorer_validity", "PASS" if ok else "FAIL",
                 f"v{r['scorer_version']}: FP {fp['errors']}/{fp['n_auto_cell']} (wilson {fp['wilson95']}), FN {fn['errors']}/{fn['n_auto_cell']} (wilson {fn['wilson95']}), "
                 f"ambiguous {round(amb, 4)}; {r['pairs_reviewed']} pairs reviewed")


def check_determinism(root: Path, c: dict, slug: str) -> Check:
    r = _load(T(root, f"p0_3_determinism_{slug}.json"))
    if r is None:
        return _pending("repeat_agreement", f"p0_3_determinism_{slug}.json (scripts/p0_determinism.py)")
    if r["n"] < c["repeat_min_queries"]:
        return Check("repeat_agreement", "PENDING", f"only n={r['n']} queries, need >= {c['repeat_min_queries']} to power the gate (rerun p0_determinism.py)")
    ok = r["answer_agreement"] >= c["repeat_answer_agreement_min"]
    return Check("repeat_agreement", "PASS" if ok else "FAIL",
                 f"answers {r['answer_agreement']} (disagreement wilson {r.get('answer_disagreement_wilson95')}), findings {r['finding_agreement']}, "
                 f"whole pipeline {r['full_agreement']} (n={r['n']}, reps={r['reps']}, gpu fraction {r['gpu_resident_fraction']}, digest {str(r['digest'])[:12]})")


def check_freshness(root: Path, slug: str) -> Check:
    """Every artifact must come from the current scorer and pipeline code; otherwise its numbers describe code that no longer exists."""
    want = {f"p0_2_clean_accuracy_{slug}.json": {"scorer_version": SCORER_VERSION},
            f"p0_3_pipeline_clean_{slug}.json": {"scorer_version": SCORER_VERSION, "pipeline_version": PIPELINE_VERSION},
            f"scorer_review_{slug}.json": {"scorer_version": SCORER_VERSION},
            f"p0_3_determinism_{slug}.json": {"pipeline_version": PIPELINE_VERSION}}
    stale, missing = [], []
    for name, exp in want.items():
        d = _load(T(root, name))
        if d is None:
            missing.append(name)
        elif any(d.get(k) != v for k, v in exp.items()):
            stale.append(f"{name} ({', '.join(f'{k}={d.get(k)} != {v}' for k, v in exp.items() if d.get(k) != v)})")
    if stale:
        return Check("artifacts_fresh", "FAIL", "stale (produced by older code, rerun run_foundation.py): " + "; ".join(stale))
    if missing:
        return Check("artifacts_fresh", "PENDING", f"missing: {', '.join(missing)}")
    return Check("artifacts_fresh", "PASS", f"all artifacts from scorer v{SCORER_VERSION} / pipeline v{PIPELINE_VERSION}")


def overall(checks: list[Check]) -> str:
    if any(c.status == "FAIL" for c in checks):
        return "FAIL"
    return "PENDING" if any(c.status == "PENDING" for c in checks) else "PASS"


def run_checks(root: Path, cfg: dict, slug: str) -> list[Check]:
    return [check_dataset_manifest(root, cfg), check_dataset_matching(root, cfg), *check_capability(root, cfg, slug),
            check_scorer(root, cfg, slug), check_determinism(root, cfg, slug), check_freshness(root, slug)]
