from rsets.selection import better, choose, eligible

CFG = {"eligibility": {"foundation_gate": "PASS", "pipeline_accuracy_min": 0.9, "pipeline_dependent_frac_min": 0.3, "repeat_answer_agreement_min": 0.98},
       "ranking": ["repeat_answer_agreement", "pipeline_dependent_frac", "-seconds_per_pipeline_run"],
       "tolerance": {"repeat_answer_agreement": 0.01, "pipeline_dependent_frac": 0.03, "seconds_per_pipeline_run": 0.5}}


def m(slug, gate="PASS", acc=0.97, dep=0.5, agree=1.0, sec=4.0):
    return {"slug": slug, "foundation_gate": gate, "pipeline_accuracy": acc, "pipeline_dependent_frac": dep, "repeat_answer_agreement": agree, "seconds_per_pipeline_run": sec}


def test_eligibility_reasons():
    ok, why = eligible(m("a", gate="FAIL", acc=0.5), CFG)
    assert not ok and any("foundation" in w for w in why) and any("pipeline_accuracy" in w for w in why)
    assert eligible({"slug": "x", "foundation_gate": "PASS"}, CFG)[0] is False        # missing metrics are not eligible


def test_ranking_with_tolerance():
    a, b = m("a", agree=1.0, dep=0.50, sec=4), m("b", agree=0.995, dep=0.60, sec=9)
    assert better(b, a, CFG)                       # agreement tie (within 0.01) -> larger pool wins even though slower
    assert not better(a, b, CFG)
    c = m("c", agree=0.98, dep=0.9)
    assert better(a, c, CFG)                       # agreement differs by 0.02 > tolerance -> stability decides


def test_choose_picks_best_eligible():
    best, why = choose([m("a", gate="PENDING"), m("b"), m("c", dep=0.7)], CFG)
    assert best["slug"] == "c" and why["a"] and not why["b"]
    assert choose([m("a", gate="FAIL")], CFG)[0] is None
