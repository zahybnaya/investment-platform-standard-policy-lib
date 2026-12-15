from datetime import timedelta

import pytest
from investment_platform_core import ActionType, Bar, State, load_action_space, validate_actions

from policy import Policy
from synthetic import SyntheticPortfolioView, held_position, utc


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


def _hl_bars(highs_lows_closes):
    return [
        Bar(open=c, high=h, low=l, close=c, volume=1.0, timestamp=utc(2024, 1, 1) + timedelta(days=i))
        for i, (h, l, c) in enumerate(highs_lows_closes)
    ]


@pytest.mark.parametrize("bad_kwargs", [{"entry_window": 1}, {"exit_window": 0}])
def test_rejects_invalid_parameters(bad_kwargs):
    with pytest.raises(ValueError):
        Policy(**bad_kwargs)


def test_buys_on_a_new_high_breakout():
    policy = Policy(entry_window=3, exit_window=2)
    action_space = load_action_space(("SPY",))
    bars = _hl_bars([(100, 95, 98), (102, 96, 100), (101, 97, 99), (110, 99, 109)])
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=1000.0))

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.BUY


def test_no_entry_without_a_breakout():
    policy = Policy(entry_window=3, exit_window=2)
    action_space = load_action_space(("SPY",))
    bars = _hl_bars([(100, 95, 98), (102, 96, 100), (101, 97, 99), (101, 97, 100)])
    state = State(as_of=bars[-1].timestamp, market=_FixedMarket(bars, bars[-1].timestamp), portfolio=SyntheticPortfolioView(cash=1000.0))
    assert policy.decide(state, action_space) == []


def test_exits_on_a_new_low_breakdown():
    policy = Policy(entry_window=3, exit_window=2)
    action_space = load_action_space(("SPY",))
    bars = _hl_bars([(100, 95, 98), (100, 90, 92), (100, 92, 93), (94, 80, 85)])
    held = {"SPY": held_position("SPY", quantity=5.0, price=98.0)}
    state = State(
        as_of=bars[-1].timestamp,
        market=_FixedMarket(bars, bars[-1].timestamp),
        portfolio=SyntheticPortfolioView(cash=0.0, held=held),
    )

    actions = validate_actions(policy.decide(state, action_space), action_space)
    assert len(actions) == 1
    assert actions[0].action_type == ActionType.SELL
