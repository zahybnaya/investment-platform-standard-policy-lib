from datetime import timedelta

import pytest
from investment_platform_core import ActionType, State, load_action_space, validate_actions

from policy import Policy, _parse_horizons
from synthetic import SyntheticPortfolioView, bar, held_position, utc


class _FixedMarket:
    def __init__(self, bars, as_of):
        self._bars = bars
        self.as_of = as_of
        self.default_resolution = "1d"

    def get_bars(self, ticker, start, end=None, resolution=None, format="dataframe", **kwargs):
        end = self.as_of if end is None else end
        return [b for b in self._bars if start <= b.timestamp <= end]

    def latest_bar(self, ticker, resolution=None):
        return self._bars[-1] if self._bars else None

    def latest_price(self, ticker):
        b = self.latest_bar(ticker)
        return None if b is None else b.close


def _series(closes):
    return [bar(c, utc(2024, 1, 1) + timedelta(days=i)) for i, c in enumerate(closes)]


def test_parse_horizons_valid():
    assert _parse_horizons("5, 10, 20") == (5, 10, 20)


@pytest.mark.parametrize("bad", ["5", "5,5", "0,10", "a,b", "", "5,-1"])
def test_parse_horizons_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        _parse_horizons(bad)


@pytest.mark.parametrize("bad_kwargs", [{"vote_threshold": 0}, {"vote_threshold": 1.5}])
def test_rejects_invalid_vote_threshold(bad_kwargs):
    with pytest.raises(ValueError):
        Policy(**bad_kwargs)


def test_buys_when_all_horizons_agree_up():
    closes = [100.0 + i for i in range(11)]  # strictly increasing
    policy = Policy(horizons="3,5,10", vote_threshold=0.5)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=1000.0))

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.BUY


def test_sells_when_all_horizons_agree_down():
    closes = [110.0 - i for i in range(11)]
    policy = Policy(horizons="3,5,10", vote_threshold=0.5)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    held = {"SPY": held_position("SPY", quantity=5.0, price=110.0)}
    state = State(
        as_of=bars[-1].timestamp,
        market=_FixedMarket(bars, bars[-1].timestamp),
        portfolio=SyntheticPortfolioView(cash=0.0, held=held),
    )

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.SELL


def test_no_action_on_a_weak_split_vote():
    # 3-bar horizon is down (110 < 115, the close 3 bars back) while the
    # 10-bar horizon is up (110 > 90, the close 10 bars back) -> votes
    # [-1, +1], net score 0, below threshold.
    closes = [90.0, 95.0, 100.0, 105.0, 110.0, 112.0, 114.0, 115.0, 112.0, 111.0, 110.0]
    policy = Policy(horizons="3,10", vote_threshold=0.9)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=1000.0))
    assert policy.decide(state, action_space) == []
