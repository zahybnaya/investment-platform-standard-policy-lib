from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from numbers import Integral

from investment_platform_core import ActionSpace, BaseAction, State


class Policy:
    """Donchian channel breakout (the "Turtle" system): buy on a new
    `entry_window`-bar high, exit on a new `exit_window`-bar low.
    """

    name = "DonchianBreakout"

    def __init__(self, entry_window: int = 20, exit_window: int = 10) -> None:
        if isinstance(entry_window, bool) or not isinstance(entry_window, Integral) or entry_window < 2:
            raise ValueError("entry_window must be an integer >= 2.")
        if isinstance(exit_window, bool) or not isinstance(exit_window, Integral) or exit_window < 1:
            raise ValueError("exit_window must be a positive integer.")
        self.entry_window = int(entry_window)
        self.exit_window = int(exit_window)

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        if len(action_space.ticker_set) != 1:
            raise ValueError(
                f"{self.name} trades exactly one ticker; received {action_space.ticker_set!r}."
            )
        ticker = action_space.ticker_set[0]
        lookback_days = self.entry_window * 2 + 10
        bars = state.market.get_bars(
            ticker, start=state.as_of - timedelta(days=lookback_days), end=state.as_of
        )
        if len(bars) <= self.entry_window:
            return []

        current = bars[-1]
        prior = bars[:-1]  # exclude the current bar: breakout vs. *prior* extremes, never itself

        held = state.portfolio.has_position(ticker)
        if not held:
            entry_high = max(b.high for b in prior[-self.entry_window :])
            if current.close > entry_high:
                cash = state.portfolio.cash
                if cash > 0:
                    return [action_space.actions["buy"].for_symbol(ticker).with_budget(cash)]
        elif len(prior) >= self.exit_window:
            exit_low = min(b.low for b in prior[-self.exit_window :])
            if current.close < exit_low:
                quantity = state.portfolio.quantity(ticker)
                if quantity > 0:
                    return [action_space.actions["sell"].for_symbol(ticker).with_quantity(quantity)]
        return []
