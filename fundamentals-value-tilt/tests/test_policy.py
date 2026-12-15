import pytest

from policy import PlaceholderDataUnavailable, Policy


def test_construction_refuses_and_names_the_missing_data():
    with pytest.raises(PlaceholderDataUnavailable, match="fundamentals data"):
        Policy()


def test_construction_refuses_regardless_of_arguments():
    with pytest.raises(PlaceholderDataUnavailable):
        Policy(rebalance_every=10)
