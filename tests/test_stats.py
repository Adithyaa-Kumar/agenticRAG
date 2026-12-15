from rsets.stats import wilson


def test_wilson_basic():
    lo, hi = wilson(0, 50)
    assert lo == 0.0 and 0.05 < hi < 0.09
    assert wilson(0, 0) == (0.0, 1.0) and wilson(10, 10)[1] == 1.0
