from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from numbers import Integral, Real
from statistics import stdev

from investment_platform_core import ActionSpace, BaseAction, State


class Policy:
    """Inverse-volatility risk parity across a fixed basket: weight each
    ticker inversely to its trailing realized volatility, so each
    contributes roughly equal risk rather than equal capital.
    """

    name = "InverseVolatilityRiskParity"

    def __init__(
        self,
        tickers: list[str],
        vol_lookback_bars: int = 60,
        rebalance_every: int = 21,
        rebalance_band: float = 0.05,
    ) -> None:
        if (
            not isinstance(tickers, (list, tuple))
            or len(tickers) < 2
            or any(not isinstance(t, str) or not t for t in tickers)
            or len(set(tickers)) != len(tickers)
        ):
            raise ValueError("tickers must be a list of at least 2 unique, non-empty symbols.")
        if isinstance(vol_lookback_bars, bool) or not isinstance(vol_lookback_bars, Integral) or vol_lookback_bars < 2:
            raise ValueError("vol_lookback_bars must be an integer >= 2.")
        if isinstance(rebalance_every, bool) or not isinstance(rebalance_every, Integral) or rebalance_every < 1:
            raise ValueError("rebalance_every must be a positive integer.")
        if isinstance(rebalance_band, bool) or not isinstance(rebalance_band, Real) or not (0 < rebalance_band < 1):
            raise ValueError("rebalance_band must be a number strictly between 0 and 1.")
        self.tickers = list(tickers)
        self.vol_lookback_bars = int(vol_lookback_bars)
        self.rebalance_every = int(rebalance_every)
        self.rebalance_band = float(rebalance_band)
        self._tick = -1

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        if sorted(action_space.ticker_set) != sorted(self.tickers):
            raise ValueError(
                f"{self.name} requires exactly the configured tickers {self.tickers!r}; "
                f"received {action_space.ticker_set!r}."
            )
        self._tick += 1

        volatilities: dict[str, float] = {}
        prices: dict[str, float] = {}
        for ticker in self.tickers:
            bars = state.market.get_bars(
                ticker,
                start=state.as_of - timedelta(days=self.vol_lookback_bars * 2 + 10),
                end=state.as_of,
            )
            if len(bars) <= self.vol_lookback_bars:
                return []
            closes = [b.close for b in bars][-(self.vol_lookback_bars + 1) :]
            returns = [closes[i] / closes[i - 1] - 1.0 for i in range(1, len(closes))]
            volatility = stdev(returns)
            if volatility <= 0:
                return []
            volatilities[ticker] = volatility
            prices[ticker] = closes[-1]

        if self._tick % self.rebalance_every != 0:
            return []

        inverse_vol = {ticker: 1.0 / vol for ticker, vol in volatilities.items()}
        total_inverse_vol = sum(inverse_vol.values())
        weights = {ticker: value / total_inverse_vol for ticker, value in inverse_vol.items()}

        equity = state.portfolio.total_equity
        if equity <= 0:
            return []

        sells: list[BaseAction] = []
        buys: list[tuple[str, float]] = []
        sell_proceeds = 0.0
        for ticker in self.tickers:
            position = state.portfolio.position(ticker)
            current_value = position.market_value if position is not None else 0.0
            current_weight = current_value / equity
            target_weight = weights[ticker]
            if abs(target_weight - current_weight) < self.rebalance_band:
                continue
            diff_value = target_weight * equity - current_value
            if diff_value < 0:
                quantity = min(-diff_value / prices[ticker], state.portfolio.quantity(ticker))
                if quantity > 0:
                    sells.append(action_space.actions["sell"].for_symbol(ticker).with_quantity(quantity))
                    sell_proceeds += quantity * prices[ticker]
            else:
                buys.append((ticker, diff_value))

        available_cash = state.portfolio.cash + sell_proceeds
        total_buy_value = sum(value for _, value in buys)
        scale = min(1.0, available_cash / total_buy_value) if total_buy_value > 0 else 1.0

        actions: list[BaseAction] = list(sells)
        for ticker, value in buys:
            budget = value * scale
            if budget > 0:
                actions.append(action_space.actions["buy"].for_symbol(ticker).with_budget(budget))
        return actions
