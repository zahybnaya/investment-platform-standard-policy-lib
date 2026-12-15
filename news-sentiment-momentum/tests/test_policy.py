import pytest

from policy import PlaceholderDataUnavailable, Policy


def test_construction_refuses_and_names_the_missing_data():
    with pytest.raises(PlaceholderDataUnavailable, match="news/text sentiment"):
        Policy()


def test_construction_refuses_regardless_of_arguments():
    with pytest.raises(PlaceholderDataUnavailable):
        Policy(sentiment_lookback_bars=3, sentiment_threshold=0.5)
