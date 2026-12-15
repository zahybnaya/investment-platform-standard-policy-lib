from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from math import isfinite
from numbers import Integral

from investment_platform_core import ActionSpace, BaseAction, State


class Policy:
    """Invest above a configurable SMA trend filter; move to cash at or below it."""

    name = "TrendFollowing"

    def __init__(self, window: int = 200) -> None:
        if isinstance(window, bool) or not isinstance(window, Integral) or window < 1:
            raise ValueError("window must be a positive integer.")
        self.window = int(window)
        self._closes: deque[float] = deque(maxlen=self.window)

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        if len(action_space.ticker_set) != 1:
            raise ValueError(
                f"{self.name} trades exactly one ticker; received {action_space.ticker_set!r}."
            )
        ticker = action_space.ticker_set[0]
        price = state.market.latest_price(ticker)
        if price is None:
            return []
        if not isfinite(price) or price <= 0:
            raise ValueError(f"{ticker} closing price must be positive and finite.")
        self._closes.append(price)
        if len(self._closes) < self.window:
            return []

        moving_average = sum(self._closes) / self.window
        held = state.portfolio.has_position(ticker)
        if price > moving_average and not held:
            cash = state.portfolio.cash
            if cash > 0:
                return [action_space.actions["buy"].for_symbol(ticker).with_budget(cash)]
        elif price <= moving_average and held:
            quantity = state.portfolio.quantity(ticker)
            if quantity > 0:
                return [action_space.actions["sell"].for_symbol(ticker).with_quantity(quantity)]
        return []
