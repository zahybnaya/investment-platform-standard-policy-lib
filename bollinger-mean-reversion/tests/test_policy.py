from datetime import timedelta

import pytest
from investment_platform_core import ActionType, State, load_action_space, validate_actions

from policy import Policy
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


@pytest.mark.parametrize("bad_kwargs", [{"window": 1}, {"num_std": 0}])
def test_rejects_invalid_parameters(bad_kwargs):
    with pytest.raises(ValueError):
        Policy(**bad_kwargs)


def test_buys_below_the_lower_band():
    closes = [100.0] * 9 + [80.0]  # a sharp drop well below a tight band
    policy = Policy(window=10, num_std=2.0)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=1000.0))

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.BUY


def test_no_entry_inside_the_bands():
    closes = [100.0, 101.0, 99.0, 100.0, 101.0, 99.0, 100.0, 101.0, 99.0, 100.0]
    policy = Policy(window=10, num_std=2.0)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=1000.0))
    assert policy.decide(state, action_space) == []


def test_exits_once_price_reverts_to_the_mean():
    closes = [100.0] * 9 + [105.0]  # well above its own window's mean
    policy = Policy(window=10, num_std=2.0)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    held = {"SPY": held_position("SPY", quantity=10.0, price=80.0)}
    state = State(
        as_of=bars[-1].timestamp,
        market=_FixedMarket(bars, bars[-1].timestamp),
        portfolio=SyntheticPortfolioView(cash=0.0, held=held),
    )

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.SELL
