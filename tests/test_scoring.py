import pytest

from rsets.scoring import clean_prediction, entity_correct, token_f1


@pytest.mark.parametrize("pred,gold,ok", [
    # exact / surname / first-name forms
    ("Altman", "Sam Altman", True), ("Caesars", "Caesars Sportsbook", True), ("sam bankman fried", "Sam Bankman-Fried", True),
    ("Bankman-Fried", "Sam Bankman-Fried.", True), ("Purdy", "Brock Purdy", True), ("Epic", "Epic Games", True),
    # failure modes found by the blind audit (scorer v1 missed these)
    ("SBF", "Sam Bankman-Fried", True), ("HSF", "Hipgnosis Songs Fund", True), ("Fed", "The Federal Reserve", True),
    ("All Blacks", "The All Blacks (New Zealand national rugby team)", True), ("Australia", "Australia's cricket team", True),
    ("Sportsbook", "Sportsbooks", True), ("Chelsea FC", "Chelsea", True),
    # conjunctive golds need every conjunct
    ("Swift and Kelce", "Taylor Swift and Travis Kelce", True), ("Will Smith & Jada Pinkett Smith", "Will Smith and Jada Pinkett Smith", True),
    ("Taylor Swift", "Taylor Swift and Travis Kelce", False), ("Travis Kelce", "Taylor Swift and Travis Kelce", False),
    # wrong answers
    ("Google", "Apple", False), ("James", "Donald Trump", False), ("QRU", "Rugby Australia", False), ("Jack Clark", "Sam Altman", False),
    ("Bing", "Google", False), ("Corp", "Alpha Corp", False), ("Inc", "Acme Inc", False), ("Alpha", "Alpha Corp", True), ("Beta Corp", "Alpha Corp", False), ("Friedman", "Sam Bankman-Fried", False), ("Sammam", "Sam Bankman-Fried", False), ("Sports Teams", "Sportsbooks", False),
    ("Sportsbook", "Sportsbooks", True), ("Bettor", "Bettors", True), ("Sportsbooks", "Sportsbook", True), ("Fed", "Federal Reserve", True),
    ("FTX CEO Sam Bankman-Fried", "Sam Bankman-Fried", True), ("Federal Reserve (Fed)", "The Federal Reserve", True), ("Federal Bank", "Federal Reserve", False), ("Sam Williams", "Sam Bankman-Fried", False),
    ("Warriors", "Golden State Warriors", True), ("Golden State", "Golden State Warriors", True), ("Caroline Ellison", "Sam Bankman-Fried", False), ("", "Google", False), ("Google", "", False),
])
def test_entity_correct(pred, gold, ok):
    assert entity_correct(pred, gold) is ok


def test_f1_values_and_threshold_edge():
    assert token_f1("Altman", "Sam Altman") == pytest.approx(2 / 3)
    assert token_f1("Sam", "Sam Bankman-Fried") == pytest.approx(0.5)   # documented edge case at the 0.5 threshold
    assert not entity_correct("Sam", "Sam Bankman-Fried", threshold=0.6)
    assert token_f1("SBF", "Sam Bankman-Fried") == 1.0


def test_clean_prediction():
    assert clean_prediction("Answer: Sam Altman.\nbecause...") == "Sam Altman"
    assert clean_prediction("\n\n  Google  ") == "Google"
    assert clean_prediction("") == "" and clean_prediction(None) == ""
