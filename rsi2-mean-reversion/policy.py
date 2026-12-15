from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from numbers import Integral, Real
from statistics import mean

from investment_platform_core import ActionSpace, BaseAction, State


def _rsi(closes: list[float], period: int) -> float | None:
    if len(closes) <= period:
        return None
    gains = []
    losses = []
    for i in range(-period, 0):
        change = closes[i] - closes[i - 1]
        gains.append(max(change, 0.0))
        losses.append(max(-change, 0.0))
    avg_gain = mean(gains)
    avg_loss = mean(losses)
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100.0 - 100.0 / (1.0 + rs)


class Policy:
    """RSI(2) mean reversion: buy a short-horizon oversold dip, but only in
    an established uptrend (price above its long-term SMA); exit on an
    RSI rebound.
    """

    name = "RSI2MeanReversion"

    def __init__(
        self,
        rsi_period: int = 2,
        buy_threshold: float = 10.0,
        sell_threshold: float = 70.0,
        trend_filter_window: int = 200,
    ) -> None:
        if isinstance(rsi_period, bool) or not isinstance(rsi_period, Integral) or rsi_period < 1:
            raise ValueError("rsi_period must be a positive integer.")
        if isinstance(trend_filter_window, bool) or not isinstance(trend_filter_window, Integral) or trend_filter_window < 2:
            raise ValueError("trend_filter_window must be an integer >= 2.")
        for name, value in (("buy_threshold", buy_threshold), ("sell_threshold", sell_threshold)):
            if isinstance(value, bool) or not isinstance(value, Real) or not (0 <= value <= 100):
                raise ValueError(f"{name} must be a number between 0 and 100.")
        if buy_threshold >= sell_threshold:
            raise ValueError("buy_threshold must be less than sell_threshold.")
        self.rsi_period = int(rsi_period)
        self.buy_threshold = float(buy_threshold)
        self.sell_threshold = float(sell_threshold)
        self.trend_filter_window = int(trend_filter_window)

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        if len(action_space.ticker_set) != 1:
            raise ValueError(
                f"{self.name} trades exactly one ticker; received {action_space.ticker_set!r}."
            )
        ticker = action_space.ticker_set[0]
        needed = max(self.trend_filter_window, self.rsi_period) + 1
        bars = state.market.get_bars(
            ticker, start=state.as_of - timedelta(days=needed * 2 + 10), end=state.as_of
        )
        if len(bars) < needed:
            return []
        closes = [b.close for b in bars]
        price = closes[-1]
        trend_sma = mean(closes[-self.trend_filter_window :])
        rsi = _rsi(closes, self.rsi_period)
        if rsi is None:
            return []
        held = state.portfolio.has_position(ticker)

        if not held and price > trend_sma and rsi < self.buy_threshold:
            cash = state.portfolio.cash
            if cash > 0:
                return [action_space.actions["buy"].for_symbol(ticker).with_budget(cash)]
        elif held and rsi > self.sell_threshold:
            quantity = state.portfolio.quantity(ticker)
            if quantity > 0:
                return [action_space.actions["sell"].for_symbol(ticker).with_quantity(quantity)]
        return []
