from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from numbers import Integral, Real
from statistics import mean, stdev

from investment_platform_core import ActionSpace, BaseAction, State


class Policy:
    """A trend signal gated by a realized-volatility regime: trades the
    SMA trend filter only while trailing volatility is below a trailing
    percentile cutoff, and sits in cash during the high-volatility
    regime where trend-following historically performs worst.
    """

    name = "VolatilityRegimeTrendFilter"

    def __init__(
        self,
        trend_window: int = 200,
        vol_lookback_bars: int = 20,
        regime_window: int = 252,
        high_vol_percentile: float = 0.75,
    ) -> None:
        if isinstance(trend_window, bool) or not isinstance(trend_window, Integral) or trend_window < 2:
            raise ValueError("trend_window must be an integer >= 2.")
        if isinstance(vol_lookback_bars, bool) or not isinstance(vol_lookback_bars, Integral) or vol_lookback_bars < 2:
            raise ValueError("vol_lookback_bars must be an integer >= 2.")
        if isinstance(regime_window, bool) or not isinstance(regime_window, Integral) or regime_window < 2:
            raise ValueError("regime_window must be an integer >= 2.")
        if (
            isinstance(high_vol_percentile, bool)
            or not isinstance(high_vol_percentile, Real)
            or not (0 < high_vol_percentile < 1)
        ):
            raise ValueError("high_vol_percentile must be a number strictly between 0 and 1.")
        self.trend_window = int(trend_window)
        self.vol_lookback_bars = int(vol_lookback_bars)
        self.regime_window = int(regime_window)
        self.high_vol_percentile = float(high_vol_percentile)

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        if len(action_space.ticker_set) != 1:
            raise ValueError(
                f"{self.name} trades exactly one ticker; received {action_space.ticker_set!r}."
            )
        ticker = action_space.ticker_set[0]
        needed = max(self.trend_window, self.regime_window + self.vol_lookback_bars) + 1
        bars = state.market.get_bars(
            ticker, start=state.as_of - timedelta(days=needed * 2 + 10), end=state.as_of
        )
        if len(bars) < needed:
            return []
        closes = [b.close for b in bars]

        price = closes[-1]
        sma = mean(closes[-self.trend_window :])
        trend_long = price > sma

        vol_series = []
        window_start = len(closes) - self.regime_window
        for end in range(window_start, len(closes)):
            window = closes[end - self.vol_lookback_bars : end]
            if len(window) < 2:
                continue
            returns = [window[i] / window[i - 1] - 1.0 for i in range(1, len(window))]
            vol_series.append(stdev(returns) if len(returns) > 1 else 0.0)
        if not vol_series:
            return []
        current_vol = vol_series[-1]
        threshold_index = min(int(len(vol_series) * self.high_vol_percentile), len(vol_series) - 1)
        threshold = sorted(vol_series)[threshold_index]
        high_vol_regime = current_vol >= threshold

        held = state.portfolio.has_position(ticker)
        if trend_long and not high_vol_regime and not held:
            cash = state.portfolio.cash
            if cash > 0:
                return [action_space.actions["buy"].for_symbol(ticker).with_budget(cash)]
        elif (not trend_long or high_vol_regime) and held:
            quantity = state.portfolio.quantity(ticker)
            if quantity > 0:
                return [action_space.actions["sell"].for_symbol(ticker).with_quantity(quantity)]
        return []
