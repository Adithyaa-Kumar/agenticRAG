from rsets.scorer_review import collect_pairs, read_ledger, related, review_report, write_ledger


def rows():
    mk = lambda g, pe, pc: {"gold": g, "pred_evidence": pe, "pred_closed": pc}
    return [mk("Sam Bankman-Fried", "SBF", "Elon Musk"),        # SBF: auto-correct non-exact; closed: unrelated wrong (trivial)
            mk("Google", "Google", "Bing"),                      # exact; closed: unrelated wrong (trivial)
            mk("Federal Reserve", "Fed", "Federal Bank"),        # Fed correct non-exact; 'Federal Bank' related wrong
            mk("Apple", "Google", "Apple")]                      # evidence wrong (always reviewed)


def test_collect_pairs_flags_only_nontrivial():
    pairs = collect_pairs(rows())
    need = {k for k, v in pairs.items() if v["review"]}
    assert need == {("Sam Bankman-Fried", "SBF"), ("Federal Reserve", "Fed"), ("Federal Reserve", "Federal Bank"), ("Apple", "Google")}
    assert pairs[("Google", "Google")]["review"] is False and pairs[("Sam Bankman-Fried", "Elon Musk")]["review"] is False
    assert sum(v["n"] for v in pairs.values()) == 8


def test_report_counts_errors_and_unlabeled(tmp_path):
    pairs = collect_pairs(rows())
    rep = review_report(pairs, {})
    assert len(rep["unlabeled_pairs"]) == 4
    ledger = {("Sam Bankman-Fried", "SBF"): "1", ("Federal Reserve", "Fed"): "0",       # one false positive
              ("Federal Reserve", "Federal Bank"): "?", ("Apple", "Google"): "0"}
    rep = review_report(pairs, ledger)
    assert rep["unlabeled_pairs"] == [] and rep["false_positive"]["errors"] == 1 and rep["false_negative"]["errors"] == 0
    assert rep["ambiguous_rows_auto_incorrect"] == 1 and rep["false_positive"]["n_auto_cell"] == 4
    p = tmp_path / "l.csv"; write_ledger(p, ledger, {("Apple", "Google"): "note, with comma"})
    assert read_ledger(p) == ledger


def test_related():
    assert related("Sam Bankman-Fried", "Bankman") and related("Bettors", "bettor") and not related("Google", "Elon Musk")
