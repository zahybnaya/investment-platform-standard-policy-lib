from datetime import timedelta

import pytest
from investment_platform_core import ActionType, State, load_action_space, validate_actions

from policy import Policy, _kama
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


@pytest.mark.parametrize("bad_kwargs", [{"er_period": 1}, {"fast_period": 0}, {"slow_period": 0}, {"fast_period": 10, "slow_period": 10}])
def test_rejects_invalid_parameters(bad_kwargs):
    with pytest.raises(ValueError):
        Policy(**bad_kwargs)


def test_kama_tracks_closely_in_a_clean_trend():
    closes = [100.0 + i for i in range(15)]
    kama = _kama(closes, er_period=5, fast_period=2, slow_period=30)
    assert kama is not None
    assert abs(kama - closes[-1]) < 2.0  # efficiency ratio near 1 -> fast tracking


def test_buys_above_kama():
    closes = [100.0 + i * 2 for i in range(15)]
    policy = Policy(er_period=5, fast_period=2, slow_period=10)
    action_space = load_action_space(("SPY",))
    bars = _series(closes)
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=1000.0))

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.BUY


def test_sells_at_or_below_kama():
    closes = [130.0 - i * 2 for i in range(15)]
    policy = Policy(er_period=5, fast_period=2, slow_period=10)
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
