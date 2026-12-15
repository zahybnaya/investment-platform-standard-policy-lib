from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from numbers import Integral, Real
from statistics import mean, stdev

from investment_platform_core import ActionSpace, BaseAction, State

_TRADING_DAYS_PER_YEAR = 252


class Policy:
    """Volatility-managed trend exposure: trade an SMA trend signal, but
    size the position inversely to trailing realized volatility so that
    expected exposure tracks a fixed annualized volatility target.
    """

    name = "VolatilityManagedTrend"

    def __init__(
        self,
        window: int = 200,
        target_vol: float = 0.15,
        vol_lookback_bars: int = 20,
        rebalance_band: float = 0.1,
    ) -> None:
        if isinstance(window, bool) or not isinstance(window, Integral) or window < 2:
            raise ValueError("window must be an integer >= 2.")
        if isinstance(target_vol, bool) or not isinstance(target_vol, Real) or target_vol <= 0:
            raise ValueError("target_vol must be a positive number.")
        if (
            isinstance(vol_lookback_bars, bool)
            or not isinstance(vol_lookback_bars, Integral)
            or vol_lookback_bars < 2
        ):
            raise ValueError("vol_lookback_bars must be an integer >= 2.")
        if isinstance(rebalance_band, bool) or not isinstance(rebalance_band, Real) or not (0 < rebalance_band < 1):
            raise ValueError("rebalance_band must be a number strictly between 0 and 1.")
        self.window = int(window)
        self.target_vol = float(target_vol)
        self.vol_lookback_bars = int(vol_lookback_bars)
        self.rebalance_band = float(rebalance_band)

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        if len(action_space.ticker_set) != 1:
            raise ValueError(
                f"{self.name} trades exactly one ticker; received {action_space.ticker_set!r}."
            )
        ticker = action_space.ticker_set[0]
        lookback_days = max(self.window, self.vol_lookback_bars) * 2 + 10
        bars = state.market.get_bars(
            ticker, start=state.as_of - timedelta(days=lookback_days), end=state.as_of
        )
        if len(bars) <= self.window:
            return []
        closes = [b.close for b in bars]

        sma = mean(closes[-self.window :])
        price = closes[-1]
        trend_long = price > sma

        recent = closes[-(self.vol_lookback_bars + 1) :]
        if len(recent) < 2:
            return []
        returns = [recent[i] / recent[i - 1] - 1.0 for i in range(1, len(recent))]
        if len(returns) < 2:
            return []
        daily_vol = stdev(returns)
        annualized_vol = daily_vol * (_TRADING_DAYS_PER_YEAR**0.5)
        if annualized_vol <= 0:
            return []

        target_weight = min(1.0, self.target_vol / annualized_vol) if trend_long else 0.0

        equity = state.portfolio.total_equity
        if equity <= 0:
            return []
        position = state.portfolio.position(ticker)
        current_value = position.market_value if position is not None else 0.0
        current_weight = current_value / equity

        if abs(target_weight - current_weight) < self.rebalance_band:
            return []

        target_value = target_weight * equity
        diff = target_value - current_value
        if diff > 0:
            budget = min(diff, state.portfolio.cash)
            if budget > 0:
                return [action_space.actions["buy"].for_symbol(ticker).with_budget(budget)]
        else:
            held_quantity = state.portfolio.quantity(ticker)
            quantity_to_sell = min(-diff / price, held_quantity)
            if quantity_to_sell > 0:
                return [action_space.actions["sell"].for_symbol(ticker).with_quantity(quantity_to_sell)]
        return []
