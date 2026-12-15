from datetime import timedelta

import pytest
from investment_platform_core import ActionType, TradeAction, load_action_space, validate_actions

from policy import Policy
from synthetic import utc


def test_rejects_bad_lookback():
    with pytest.raises(ValueError):
        Policy(lookback_bars=1)


def test_rejects_bad_rebalance():
    with pytest.raises(ValueError):
        Policy(rebalance_every=0)


def test_rejects_multi_ticker_space():
    policy = Policy(lookback_bars=5, rebalance_every=1)
    action_space = load_action_space(("SPY", "QQQ"))
    from synthetic import make_state

    state = make_state(utc(2024, 1, 1), {"SPY": 100.0, "QQQ": 100.0}, cash=1000.0)
    with pytest.raises(ValueError):
        policy.decide(state, action_space)


class _FixedMarket:
    """A MarketView returning a fixed, caller-supplied bar series."""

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
        bar = self.latest_bar(ticker)
        return None if bar is None else bar.close


def _bars(closes, start_day=1):
    from synthetic import bar

    return [bar(close, utc(2024, 1, start_day) + timedelta(days=i)) for i, close in enumerate(closes)]


def test_buys_on_positive_momentum_at_rebalance():
    from investment_platform_core import State
    from synthetic import SyntheticPortfolioView

    policy = Policy(lookback_bars=3, rebalance_every=1)
    action_space = load_action_space(("SPY",))
    closes = [100.0, 101.0, 102.0, 110.0]  # up over the 3-bar lookback
    bars = _bars(closes)
    market = _FixedMarket(bars, as_of=bars[-1].timestamp)
    state = State(as_of=bars[-1].timestamp, market=market, portfolio=SyntheticPortfolioView(cash=1000.0))

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.BUY


def test_sells_on_negative_momentum_at_rebalance():
    from investment_platform_core import State
    from synthetic import SyntheticPortfolioView, held_position

    policy = Policy(lookback_bars=3, rebalance_every=1)
    action_space = load_action_space(("SPY",))
    closes = [110.0, 105.0, 101.0, 95.0]  # down over the 3-bar lookback
    bars = _bars(closes)
    market = _FixedMarket(bars, as_of=bars[-1].timestamp)
    held = {"SPY": held_position("SPY", quantity=5.0, price=110.0)}
    portfolio = SyntheticPortfolioView(cash=0.0, held=held)
    state = State(as_of=bars[-1].timestamp, market=market, portfolio=portfolio)

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.SELL


def test_skips_rebalance_off_schedule():
    from investment_platform_core import State
    from synthetic import SyntheticPortfolioView

    policy = Policy(lookback_bars=3, rebalance_every=5)
    action_space = load_action_space(("SPY",))
    closes = [100.0, 101.0, 102.0, 110.0]
    bars = _bars(closes)
    market = _FixedMarket(bars, as_of=bars[-1].timestamp)
    state = State(as_of=bars[-1].timestamp, market=market, portfolio=SyntheticPortfolioView(cash=1000.0))

    policy._tick = 0  # first call below becomes tick 1, not a multiple of 5
    actions = policy.decide(state, action_space)
    assert actions == []
