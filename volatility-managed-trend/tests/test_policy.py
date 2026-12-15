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


@pytest.mark.parametrize("bad_kwargs", [{"window": 1}, {"target_vol": 0}, {"vol_lookback_bars": 1}, {"rebalance_band": 1.0}])
def test_rejects_invalid_parameters(bad_kwargs):
    with pytest.raises(ValueError):
        Policy(**bad_kwargs)


def test_rejects_multi_ticker_space():
    policy = Policy(window=3, vol_lookback_bars=2)
    action_space = load_action_space(("SPY", "QQQ"))
    bars = _series([100.0] * 5)
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=1000.0))
    with pytest.raises(ValueError):
        policy.decide(state, action_space)


def test_buys_a_low_vol_calm_uptrend_near_full_weight():
    # Very low daily vol, price well above its SMA -> target weight near 1.0.
    closes = [100.0 + i * 0.05 for i in range(10)]
    policy = Policy(window=5, vol_lookback_bars=5, target_vol=0.5, rebalance_band=0.01)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=100_000.0))

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.BUY
    assert actions[0].budget > 50_000.0  # most of equity, since vol is tiny relative to target


def test_sells_down_when_trend_turns_flat():
    closes = [110.0 - i * 1.5 for i in range(10)]  # trending down, below any reasonable SMA
    policy = Policy(window=5, vol_lookback_bars=5, rebalance_band=0.01)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    held = {"SPY": held_position("SPY", quantity=100.0, price=closes[0])}
    state = State(
        as_of=bars[-1].timestamp,
        market=_FixedMarket(bars, bars[-1].timestamp),
        portfolio=SyntheticPortfolioView(cash=0.0, invested_value=100.0 * closes[0], held=held),
    )

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.SELL


def test_no_action_within_the_rebalance_band():
    closes = [100.0 + i * 0.05 for i in range(10)]
    policy = Policy(window=5, vol_lookback_bars=5, target_vol=0.5, rebalance_band=0.9)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    held = {"SPY": held_position("SPY", quantity=1000.0, price=closes[-1])}
    state = State(
        as_of=bars[-1].timestamp,
        market=_FixedMarket(bars, bars[-1].timestamp),
        portfolio=SyntheticPortfolioView(cash=0.0, invested_value=1000.0 * closes[-1], held=held),
    )
    actions = policy.decide(state, action_space)
    assert actions == []
