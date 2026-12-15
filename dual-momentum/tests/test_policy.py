from datetime import timedelta

import pytest
from investment_platform_core import ActionType, State, load_action_space, validate_actions

from policy import Policy
from synthetic import SyntheticPortfolioView, bar, held_position, utc


def test_rejects_too_few_tickers():
    with pytest.raises(ValueError):
        Policy(tickers=["SPY"])


def test_rejects_duplicate_tickers():
    with pytest.raises(ValueError):
        Policy(tickers=["SPY", "SPY"])


def test_rejects_mismatched_action_space():
    policy = Policy(tickers=["SPY", "QQQ"], lookback_bars=3, rebalance_every=1)
    action_space = load_action_space(("SPY", "AMD"))
    state = State(
        as_of=utc(2024, 1, 1),
        market=_FixedMarket({}, as_of=utc(2024, 1, 1)),
        portfolio=SyntheticPortfolioView(cash=1000.0),
    )
    with pytest.raises(ValueError):
        policy.decide(state, action_space)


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


def test_rotates_into_the_best_performer_with_positive_absolute_momentum():
    policy = Policy(tickers=["SPY", "QQQ"], lookback_bars=3, rebalance_every=1)
    action_space = load_action_space(("SPY", "QQQ"))
    bars = {
        "SPY": _series([100.0, 101.0, 102.0, 103.0]),  # +3%
        "QQQ": _series([100.0, 105.0, 112.0, 120.0]),  # +20%, the winner
    }
    as_of = bars["SPY"][-1].timestamp
    market = _FixedMarket(bars, as_of=as_of)
    state = State(as_of=as_of, market=market, portfolio=SyntheticPortfolioView(cash=1000.0))

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].symbol == "QQQ"
    assert actions[0].action_type == ActionType.BUY


def test_goes_to_cash_when_the_winner_has_negative_absolute_momentum():
    policy = Policy(tickers=["SPY", "QQQ"], lookback_bars=3, rebalance_every=1)
    action_space = load_action_space(("SPY", "QQQ"))
    bars = {
        "SPY": _series([100.0, 95.0, 90.0, 85.0]),  # -15%, still the best of the two
        "QQQ": _series([100.0, 80.0, 60.0, 40.0]),  # -60%
    }
    as_of = bars["SPY"][-1].timestamp
    held = {"SPY": held_position("SPY", quantity=10.0, price=100.0)}
    market = _FixedMarket(bars, as_of=as_of)
    state = State(as_of=as_of, market=market, portfolio=SyntheticPortfolioView(cash=0.0, held=held))

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].symbol == "SPY"
    assert actions[0].action_type == ActionType.SELL
