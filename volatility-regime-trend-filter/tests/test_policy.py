import math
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


KWARGS = dict(trend_window=5, vol_lookback_bars=3, regime_window=10, high_vol_percentile=0.75)


@pytest.mark.parametrize(
    "bad_kwargs",
    [{"trend_window": 1}, {"vol_lookback_bars": 1}, {"regime_window": 1}, {"high_vol_percentile": 1.0}],
)
def test_rejects_invalid_parameters(bad_kwargs):
    with pytest.raises(ValueError):
        Policy(**bad_kwargs)


def test_buys_in_an_uptrend_during_a_low_vol_regime():
    # A calm, steady uptrend: low and roughly constant volatility throughout.
    closes = [100.0 + i + 0.1 * math.sin(i) for i in range(20)]
    policy = Policy(**KWARGS)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=1000.0))

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.BUY


def test_exits_when_volatility_spikes_into_the_high_vol_regime():
    # Calm uptrend, then a sharp, large final move that spikes trailing vol
    # well above its own recent history -- the trend is still "up" (price
    # above its SMA), but the regime gate should force an exit anyway.
    closes = [100.0 + i * 0.2 for i in range(16)] + [103.5, 130.0]
    policy = Policy(**KWARGS)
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


def test_exits_on_a_bearish_trend_regardless_of_vol():
    closes = [120.0 - i for i in range(20)]
    policy = Policy(**KWARGS)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    held = {"SPY": held_position("SPY", quantity=10.0, price=closes[0])}
    state = State(
        as_of=bars[-1].timestamp,
        market=_FixedMarket(bars, bars[-1].timestamp),
        portfolio=SyntheticPortfolioView(cash=0.0, held=held),
    )

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.SELL
