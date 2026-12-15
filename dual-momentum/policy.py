from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from numbers import Integral

from investment_platform_core import ActionSpace, BaseAction, State


class Policy:
    """Dual momentum: relative momentum picks the best performer in a
    basket; absolute momentum (its own trailing return must be positive)
    decides whether to hold it at all, else the instance sits in cash.
    """

    name = "DualMomentum"

    def __init__(
        self,
        tickers: list[str],
        lookback_bars: int = 252,
        rebalance_every: int = 21,
    ) -> None:
        if (
            not isinstance(tickers, (list, tuple))
            or len(tickers) < 2
            or any(not isinstance(t, str) or not t for t in tickers)
            or len(set(tickers)) != len(tickers)
        ):
            raise ValueError("tickers must be a list of at least 2 unique, non-empty symbols.")
        if isinstance(lookback_bars, bool) or not isinstance(lookback_bars, Integral) or lookback_bars < 2:
            raise ValueError("lookback_bars must be an integer >= 2.")
        if isinstance(rebalance_every, bool) or not isinstance(rebalance_every, Integral) or rebalance_every < 1:
            raise ValueError("rebalance_every must be a positive integer.")
        self.tickers = list(tickers)
        self.lookback_bars = int(lookback_bars)
        self.rebalance_every = int(rebalance_every)
        self._tick = -1

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        if sorted(action_space.ticker_set) != sorted(self.tickers):
            raise ValueError(
                f"{self.name} requires exactly the configured tickers {self.tickers!r}; "
                f"received {action_space.ticker_set!r}."
            )
        self._tick += 1

        returns: dict[str, float] = {}
        for ticker in self.tickers:
            bars = state.market.get_bars(
                ticker,
                start=state.as_of - timedelta(days=self.lookback_bars * 2 + 10),
                end=state.as_of,
            )
            if len(bars) <= self.lookback_bars:
                return []
            past_close = bars[-1 - self.lookback_bars].close
            current_close = bars[-1].close
            if past_close <= 0:
                return []
            returns[ticker] = (current_close / past_close) - 1.0

        if self._tick % self.rebalance_every != 0:
            return []

        best_ticker = max(returns, key=returns.get)
        target = best_ticker if returns[best_ticker] > 0 else None

        actions: list[BaseAction] = []
        for ticker in self.tickers:
            if ticker != target and state.portfolio.has_position(ticker):
                quantity = state.portfolio.quantity(ticker)
                if quantity > 0:
                    actions.append(action_space.actions["sell"].for_symbol(ticker).with_quantity(quantity))

        if target is not None and not state.portfolio.has_position(target):
            cash = state.portfolio.cash
            if cash > 0:
                actions.append(action_space.actions["buy"].for_symbol(target).with_budget(cash))

        return actions
