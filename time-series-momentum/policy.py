from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from numbers import Integral

from investment_platform_core import ActionSpace, BaseAction, State


class Policy:
    """Absolute (time-series) momentum: long when trailing total return is
    positive, flat otherwise, rebalanced on a fixed schedule.
    """

    name = "TimeSeriesMomentum"

    def __init__(self, lookback_bars: int = 252, rebalance_every: int = 21) -> None:
        if isinstance(lookback_bars, bool) or not isinstance(lookback_bars, Integral) or lookback_bars < 2:
            raise ValueError("lookback_bars must be an integer >= 2.")
        if isinstance(rebalance_every, bool) or not isinstance(rebalance_every, Integral) or rebalance_every < 1:
            raise ValueError("rebalance_every must be a positive integer.")
        self.lookback_bars = int(lookback_bars)
        self.rebalance_every = int(rebalance_every)
        self._tick = -1

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        if len(action_space.ticker_set) != 1:
            raise ValueError(
                f"{self.name} trades exactly one ticker; received {action_space.ticker_set!r}."
            )
        ticker = action_space.ticker_set[0]
        self._tick += 1

        bars = state.market.get_bars(
            ticker,
            start=state.as_of - timedelta(days=self.lookback_bars * 2 + 10),
            end=state.as_of,
        )
        if len(bars) <= self.lookback_bars:
            return []
        if self._tick % self.rebalance_every != 0:
            return []

        past_close = bars[-1 - self.lookback_bars].close
        current_close = bars[-1].close
        if past_close <= 0:
            return []
        momentum_positive = current_close > past_close
        held = state.portfolio.has_position(ticker)

        if momentum_positive and not held:
            cash = state.portfolio.cash
            if cash > 0:
                return [action_space.actions["buy"].for_symbol(ticker).with_budget(cash)]
        elif not momentum_positive and held:
            quantity = state.portfolio.quantity(ticker)
            if quantity > 0:
                return [action_space.actions["sell"].for_symbol(ticker).with_quantity(quantity)]
        return []
