import yaml

from rsets.phase0 import compute_metrics, decide, tier_metrics

G = yaml.safe_load(open("configs/gates/phase0.yaml"))
TIERS = ["D0", "D1", "D2"]


def row(tier, status="failed", regime="unique_singleton", loo=True, mono=False):
    return {"tier": tier, "status": status, "regime": regime, "loo_success": loo, "monotone_violation": mono}


def rows(n=25, d2_regime="multiple", d2_loo=False):
    r = []
    for t in TIERS:
        for _ in range(n):
            r.append(row(t, regime=("unique_singleton" if t == "D0" else d2_regime if t == "D2" else "unique_singleton"),
                         loo=(True if t != "D2" else d2_loo)))
    return r


BUILD = {"pairs_attempted": 100, "pairs_valid": 90, "leak_violations": 0}
RETEST = {"n": 20, "agree": 19}


def test_go_when_ambiguity_appears_and_baseline_drops():
    m = compute_metrics(rows(), BUILD, RETEST, TIERS)
    d = decide(m, G, TIERS)
    assert d["decision"] == "GO" and m["tiers"]["D2"]["ambiguity"] == 1.0 and m["tiers"]["D0"]["ambiguity"] == 0.0


def test_no_go_when_nothing_changes_with_dependence():
    d = decide(compute_metrics(rows(d2_regime="unique_singleton", d2_loo=True), BUILD, RETEST, TIERS), G, TIERS)
    assert d["decision"] == "NO-GO" and len(d["reasons"]) == 3


def test_inconclusive_with_too_few_failures():
    r = rows(25) + [row("D1", "absorbed") for _ in range(5)]
    r = [x for x in r if not (x["tier"] == "D2")][:] + [row("D2") for _ in range(5)]
    assert decide(compute_metrics(r, BUILD, RETEST, TIERS), G, TIERS)["decision"] == "INCONCLUSIVE"


def test_fix_cases():
    m = compute_metrics(rows(), BUILD, RETEST, TIERS)
    assert decide(dict(m, leak_violations=3), G, TIERS)["decision"] == "FIX"
    assert decide(compute_metrics(rows(), BUILD, {"n": 20, "agree": 10}, TIERS), G, TIERS)["decision"] == "FIX"         # unstable labels
    assert decide(compute_metrics(rows(), dict(BUILD, pairs_valid=20), RETEST, TIERS), G, TIERS)["decision"] == "FIX"   # invalid paraphrases
    weak = [row("D0", "absorbed") for _ in range(40)] + [row("D0") for _ in range(5)] + [r for r in rows() if r["tier"] != "D0"]
    assert decide(compute_metrics(weak, BUILD, RETEST, TIERS), G, TIERS)["decision"] == "FIX"                          # injection yield too low
    assert decide(compute_metrics(rows(), BUILD, {"n": 3, "agree": 3}, TIERS), G, TIERS)["notes"]                        # stability unmeasured is flagged
    mono = [row("D0", mono=True) for _ in range(10)] + [r for r in rows() if r["tier"] != "D0"]
    assert decide(compute_metrics(mono, BUILD, RETEST, TIERS), G, TIERS)["decision"] == "FIX"


def test_tier_metrics_wilson_and_regimes():
    t = tier_metrics([row("D0"), row("D0", "absorbed"), row("D0", "base_fail"), row("D0", regime="multiple", loo=False)])
    assert t["n"] == 4 and t["valid"] == 3 and t["failed"] == 2 and t["yield"] == round(2 / 3, 4) and t["ambiguity"] == 0.5 and t["regimes"] == {"unique_singleton": 1, "multiple": 1}
