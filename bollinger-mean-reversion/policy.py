from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from numbers import Integral, Real
from statistics import mean, stdev

from investment_platform_core import ActionSpace, BaseAction, State


class Policy:
    """Bollinger Band mean reversion: buy when the close drops below the
    lower band, exit when it reverts back to the middle band (the SMA).
    """

    name = "BollingerMeanReversion"

    def __init__(self, window: int = 20, num_std: float = 2.0) -> None:
        if isinstance(window, bool) or not isinstance(window, Integral) or window < 2:
            raise ValueError("window must be an integer >= 2.")
        if isinstance(num_std, bool) or not isinstance(num_std, Real) or num_std <= 0:
            raise ValueError("num_std must be a positive number.")
        self.window = int(window)
        self.num_std = float(num_std)

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        if len(action_space.ticker_set) != 1:
            raise ValueError(
                f"{self.name} trades exactly one ticker; received {action_space.ticker_set!r}."
            )
        ticker = action_space.ticker_set[0]
        bars = state.market.get_bars(
            ticker, start=state.as_of - timedelta(days=self.window * 2 + 10), end=state.as_of
        )
        if len(bars) < self.window:
            return []
        closes = [b.close for b in bars]
        recent = closes[-self.window :]
        band_mean = mean(recent)
        band_std = stdev(recent)
        lower_band = band_mean - self.num_std * band_std
        price = closes[-1]
        held = state.portfolio.has_position(ticker)

        if price < lower_band and not held:
            cash = state.portfolio.cash
            if cash > 0:
                return [action_space.actions["buy"].for_symbol(ticker).with_budget(cash)]
        elif held and price >= band_mean:
            quantity = state.portfolio.quantity(ticker)
            if quantity > 0:
                return [action_space.actions["sell"].for_symbol(ticker).with_quantity(quantity)]
        return []
