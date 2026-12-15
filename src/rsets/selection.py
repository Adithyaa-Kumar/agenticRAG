"""Model selection by a pre-declared rule (configs/gates/model_selection.yaml)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from rsets.foundation import overall, run_checks


def _load(p: Path) -> Optional[dict]:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def summarize(root: Path, found_cfg: dict, slug: str) -> dict:
    t = root / "results" / "tables"
    p2, p3, det = (_load(t / f"p0_2_clean_accuracy_{slug}.json"), _load(t / f"p0_3_pipeline_clean_{slug}.json"),
                   _load(t / f"p0_3_determinism_{slug}.json"))
    s = {"slug": slug, "foundation_gate": overall(run_checks(root, found_cfg, slug))}
    if p2:
        s.update(acc_with_evidence=p2["acc_with_evidence"], acc_closed_book=p2["acc_closed_book"], evidence_dependent_n=p2["evidence_dependent_n"])
    if p3:
        s.update(pipeline_accuracy=p3["acc_pipeline"], pipeline_dependent_frac=p3["pipeline_evidence_dependent_frac"],
                 pipeline_dependent_n=p3["pipeline_evidence_dependent_n"])
    if det:
        s.update(repeat_answer_agreement=det["answer_agreement"], finding_agreement=det["finding_agreement"],
                 seconds_per_pipeline_run=det.get("seconds_per_pipeline_run"), gpu_resident_fraction=det["gpu_resident_fraction"])
    return s


def eligible(s: dict, cfg: dict) -> tuple[bool, list[str]]:
    e, why = cfg["eligibility"], []
    if s.get("foundation_gate") != e["foundation_gate"]:
        why.append(f"foundation gate is {s.get('foundation_gate')}")
    for key, field in (("pipeline_accuracy_min", "pipeline_accuracy"), ("pipeline_dependent_frac_min", "pipeline_dependent_frac"),
                       ("repeat_answer_agreement_min", "repeat_answer_agreement")):
        v = s.get(field)
        if v is None:
            why.append(f"{field} missing")
        elif v < e[key]:
            why.append(f"{field} {v} < {e[key]}")
    return (not why, why)


def better(a: dict, b: dict, cfg: dict) -> bool:
    """True if a beats b under the lexicographic ranking with tolerances."""
    for crit in cfg["ranking"]:
        lower_better = crit.startswith("-")
        f = crit.lstrip("-")
        va, vb = a.get(f), b.get(f)
        if va is None or vb is None:
            continue
        if abs(va - vb) <= cfg.get("tolerance", {}).get(f, 0):
            continue
        return (va < vb) if lower_better else (va > vb)
    return False


def choose(summaries: list[dict], cfg: dict) -> tuple[Optional[dict], dict]:
    reasons = {}
    pool = []
    for s in summaries:
        ok, why = eligible(s, cfg)
        reasons[s["slug"]] = why
        if ok:
            pool.append(s)
    best = None
    for s in pool:
        if best is None or better(s, best, cfg):
            best = s
    return best, reasons
