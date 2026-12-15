from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from numbers import Integral

from investment_platform_core import ActionSpace, BaseAction, State


def _kama(closes: list[float], er_period: int, fast_period: int, slow_period: int) -> float | None:
    """Kaufman's Adaptive Moving Average, recomputed from the full series.

    Deterministic and stateless: calling this again with a longer
    `closes` series continues from the same seed and smoothing constants,
    so it never depends on when this function was first called.
    """
    if len(closes) <= er_period:
        return None
    fastest = 2.0 / (fast_period + 1)
    slowest = 2.0 / (slow_period + 1)
    kama = closes[0]
    for i in range(1, len(closes)):
        if i < er_period:
            kama = closes[i]
            continue
        change = abs(closes[i] - closes[i - er_period])
        volatility = sum(abs(closes[j] - closes[j - 1]) for j in range(i - er_period + 1, i + 1))
        efficiency_ratio = change / volatility if volatility > 0 else 0.0
        smoothing_constant = (efficiency_ratio * (fastest - slowest) + slowest) ** 2
        kama = kama + smoothing_constant * (closes[i] - kama)
    return kama


class Policy:
    """KAMA trend filter: an adaptive moving average that tightens in
    trending markets and widens in choppy ones, used the same way as a
    fixed-window SMA trend filter (long above it, flat at/below it).
    """

    name = "KAMATrend"

    def __init__(self, er_period: int = 10, fast_period: int = 2, slow_period: int = 30) -> None:
        for field_name, value, minimum in (
            ("er_period", er_period, 2),
            ("fast_period", fast_period, 1),
            ("slow_period", slow_period, 1),
        ):
            if isinstance(value, bool) or not isinstance(value, Integral) or value < minimum:
                raise ValueError(f"{field_name} must be an integer >= {minimum}.")
        if fast_period >= slow_period:
            raise ValueError("fast_period must be less than slow_period.")
        self.er_period = int(er_period)
        self.fast_period = int(fast_period)
        self.slow_period = int(slow_period)

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        if len(action_space.ticker_set) != 1:
            raise ValueError(
                f"{self.name} trades exactly one ticker; received {action_space.ticker_set!r}."
            )
        ticker = action_space.ticker_set[0]
        bars = state.market.get_bars(
            ticker, start=state.as_of - timedelta(days=self.er_period * 4 + 60), end=state.as_of
        )
        if len(bars) <= self.er_period:
            return []
        closes = [b.close for b in bars]
        kama = _kama(closes, self.er_period, self.fast_period, self.slow_period)
        if kama is None:
            return []
        price = closes[-1]
        held = state.portfolio.has_position(ticker)

        if price > kama and not held:
            cash = state.portfolio.cash
            if cash > 0:
                return [action_space.actions["buy"].for_symbol(ticker).with_budget(cash)]
        elif price <= kama and held:
            quantity = state.portfolio.quantity(ticker)
            if quantity > 0:
                return [action_space.actions["sell"].for_symbol(ticker).with_quantity(quantity)]
        return []
