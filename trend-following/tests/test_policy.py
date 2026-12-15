import pytest
from investment_platform_core import ActionSpace, TradeAction, load_action_space

from policy import Policy
from synthetic import held_position, make_state, utc


def space(tickers=("SPY",)) -> ActionSpace:
    return load_action_space(tickers)


def test_rejects_non_positive_window():
    with pytest.raises(ValueError):
        Policy(window=0)


def test_rejects_non_integer_window():
    with pytest.raises(ValueError):
        Policy(window=10.5)


def test_rejects_multi_ticker_action_space():
    policy = Policy(window=2)
    state = make_state(utc(2024, 1, 1), {"SPY": 100.0, "QQQ": 100.0}, cash=1000.0)
    with pytest.raises(ValueError):
        policy.decide(state, space(("SPY", "QQQ")))


def test_stays_flat_during_warmup():
    policy = Policy(window=3)
    action_space = space()
    for day, price in enumerate([100.0, 101.0], start=1):
        state = make_state(utc(2024, 1, day), {"SPY": price}, cash=1000.0)
        assert policy.decide(state, action_space) == []


def test_buys_once_price_clears_the_sma():
    policy = Policy(window=2)
    action_space = space()
    state = make_state(utc(2024, 1, 1), {"SPY": 100.0}, cash=1000.0)
    assert policy.decide(state, action_space) == []  # warm-up tick 1

    state = make_state(utc(2024, 1, 2), {"SPY": 110.0}, cash=1000.0)
    actions = policy.decide(state, action_space)
    assert len(actions) == 1
    order = actions[0]
    assert isinstance(order, TradeAction)
    assert order.symbol == "SPY"
    assert order.budget == 1000.0


def test_sells_when_price_falls_to_or_below_the_sma():
    policy = Policy(window=2)
    action_space = space()
    policy.decide(make_state(utc(2024, 1, 1), {"SPY": 100.0}, cash=1000.0), action_space)
    policy.decide(make_state(utc(2024, 1, 2), {"SPY": 110.0}, cash=1000.0), action_space)

    held = {"SPY": held_position("SPY", quantity=10.0, price=90.0)}
    state = make_state(utc(2024, 1, 3), {"SPY": 90.0}, cash=0.0, held=held)
    actions = policy.decide(state, action_space)
    assert len(actions) == 1
    order = actions[0]
    assert isinstance(order, TradeAction)
    assert order.quantity == 10.0


def test_no_trade_without_cash_on_entry_signal():
    policy = Policy(window=2)
    action_space = space()
    policy.decide(make_state(utc(2024, 1, 1), {"SPY": 100.0}, cash=0.0), action_space)
    actions = policy.decide(make_state(utc(2024, 1, 2), {"SPY": 110.0}, cash=0.0), action_space)
    assert actions == []
