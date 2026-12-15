from datetime import timedelta

import pytest
from investment_platform_core import ActionType, State, load_action_space, validate_actions

from policy import Policy
from synthetic import SyntheticPortfolioView, bar, utc


class _FixedMarket:
    def __init__(self, bars_by_ticker, as_of):
        self._bars = bars_by_ticker
        self.as_of = as_of
        self.default_resolution = "1d"

    def get_bars(self, ticker, start, end=None, resolution=None, format="dataframe", **kwargs):
        end = self.as_of if end is None else end
        return [b for b in self._bars.get(ticker, []) if start <= b.timestamp <= end]

    def latest_bar(self, ticker, resolution=None):
        series = self._bars.get(ticker, [])
        return series[-1] if series else None

    def latest_price(self, ticker):
        b = self.latest_bar(ticker)
        return None if b is None else b.close


def _series(closes):
    return [bar(c, utc(2024, 1, 1) + timedelta(days=i)) for i, c in enumerate(closes)]


@pytest.mark.parametrize(
    "bad_kwargs",
    [{"tickers": ["SPY"]}, {"tickers": ["SPY", "SPY"]}, {"tickers": ["SPY", "QQQ"], "vol_lookback_bars": 1}, {"tickers": ["SPY", "QQQ"], "rebalance_band": 1.0}],
)
def test_rejects_invalid_parameters(bad_kwargs):
    with pytest.raises(ValueError):
        Policy(**bad_kwargs)


def test_rejects_mismatched_action_space():
    policy = Policy(tickers=["SPY", "QQQ"], vol_lookback_bars=3, rebalance_every=1)
    action_space = load_action_space(("SPY", "AMD"))
    state = State(as_of=utc(2024, 1, 1), market=_FixedMarket({}, utc(2024, 1, 1)), portfolio=SyntheticPortfolioView(cash=1000.0))
    with pytest.raises(ValueError):
        policy.decide(state, action_space)


def test_allocates_more_to_the_lower_volatility_ticker():
    # SPY: tiny daily moves (low vol). QQQ: large daily moves (high vol).
    spy = [100.0 + 0.01 * ((-1) ** i) for i in range(6)]
    qqq = [100.0 + 5.0 * ((-1) ** i) for i in range(6)]
    policy = Policy(tickers=["SPY", "QQQ"], vol_lookback_bars=5, rebalance_every=1, rebalance_band=0.001)
    action_space = load_action_space(("SPY", "QQQ"))
    bars = {"SPY": _series(spy), "QQQ": _series(qqq)}
    as_of = bars["SPY"][-1].timestamp
    state = State(as_of=as_of, market=_FixedMarket(bars, as_of), portfolio=SyntheticPortfolioView(cash=100_000.0))

    actions = validate_actions(policy.decide(state, action_space), action_space)
    by_symbol = {a.symbol: a for a in actions}
    assert set(by_symbol) == {"SPY", "QQQ"}
    assert all(a.action_type == ActionType.BUY for a in actions)
    assert by_symbol["SPY"].budget > by_symbol["QQQ"].budget


def test_skips_rebalance_off_schedule():
    spy = [100.0 + 0.1 * ((-1) ** i) for i in range(6)]
    qqq = [100.0 + 0.2 * ((-1) ** i) for i in range(6)]
    policy = Policy(tickers=["SPY", "QQQ"], vol_lookback_bars=5, rebalance_every=5)
    action_space = load_action_space(("SPY", "QQQ"))
    bars = {"SPY": _series(spy), "QQQ": _series(qqq)}
    as_of = bars["SPY"][-1].timestamp
    state = State(as_of=as_of, market=_FixedMarket(bars, as_of), portfolio=SyntheticPortfolioView(cash=100_000.0))

    policy._tick = 0
    actions = policy.decide(state, action_space)
    assert actions == []
