import pytest

from rsets.scoring import clean_prediction, entity_correct, token_f1


@pytest.mark.parametrize("pred,gold,ok", [
    ("Altman", "Sam Altman", True), ("Caesars", "Caesars Sportsbook", True), ("sam bankman fried", "Sam Bankman-Fried", True),
    ("Google", "Apple", False), ("James", "Donald Trump", False), ("", "Google", False), ("Google", "", False),
])
def test_entity_correct(pred, gold, ok):
    assert entity_correct(pred, gold) is ok


def test_f1_values_and_threshold_edge():
    assert token_f1("Altman", "Sam Altman") == pytest.approx(2 / 3)
    assert token_f1("Sam", "Sam Bankman-Fried") == pytest.approx(0.5)   # documented edge case at the 0.5 threshold
    assert not entity_correct("Sam", "Sam Bankman-Fried", threshold=0.6)


def test_clean_prediction():
    assert clean_prediction("Answer: Sam Altman.\nbecause...") == "Sam Altman"
    assert clean_prediction("\n\n  Google  ") == "Google"
    assert clean_prediction("") == "" and clean_prediction(None) == ""
