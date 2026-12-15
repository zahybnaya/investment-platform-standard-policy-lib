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


@pytest.mark.parametrize(
    "bad_kwargs",
    [{"rsi_period": 0}, {"trend_filter_window": 1}, {"buy_threshold": -1}, {"sell_threshold": 101}, {"buy_threshold": 80, "sell_threshold": 70}],
)
def test_rejects_invalid_parameters(bad_kwargs):
    with pytest.raises(ValueError):
        Policy(**bad_kwargs)


def test_buys_an_oversold_dip_in_an_uptrend():
    # A steady uptrend (so the 10-bar SMA stays well below the current
    # price) followed by a 2-bar pullback (one small up-tick, one sharp
    # drop) that drives RSI(2) into oversold territory.
    closes = [90.0 + i for i in range(10)] + [99.2, 98.0]
    policy = Policy(rsi_period=2, trend_filter_window=10, buy_threshold=30.0)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=1000.0))

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.BUY


def test_no_entry_below_the_trend_filter():
    closes = [100.0 - i for i in range(5)] + [94.5, 93.5]  # downtrend: below its own SMA
    policy = Policy(rsi_period=2, trend_filter_window=5, buy_threshold=30.0)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=1000.0))
    assert policy.decide(state, action_space) == []


def test_exits_once_rsi_rebounds():
    closes = [100.0] * 3 + [101.0, 103.0]  # strong 2-bar rally
    policy = Policy(rsi_period=2, trend_filter_window=3, sell_threshold=60.0)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    held = {"SPY": held_position("SPY", quantity=10.0, price=100.0)}
    state = State(
        as_of=bars[-1].timestamp,
        market=_FixedMarket(bars, bars[-1].timestamp),
        portfolio=SyntheticPortfolioView(cash=0.0, held=held),
    )

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.SELL
