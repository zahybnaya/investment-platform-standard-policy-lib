"""Generic synthetic State/MarketView/PortfolioView for the root integration
test, which exercises every runnable policy project in this repo.

This is deliberately separate from (and not imported by) any individual
policy project's own tests -- each project stays independently importable
on its own, per the platform's "one importable policy project per folder"
contract. This module is only for `tests/test_library.py`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from investment_platform_core import Bar, Position, State


@dataclass
class GrowingMarketView:
    """A MarketView whose history accumulates as bars are appended.

    Mirrors the platform's `DataManagerMarketView` closely enough for a
    policy to exercise `get_bars`/`latest_bar`/`latest_price` lookbacks.
    """

    as_of: datetime
    history: dict[str, list[Bar]] = field(default_factory=dict)
    default_resolution: str = "1d"

    def append(self, closes: dict[str, float]) -> None:
        for ticker, close in closes.items():
            self.history.setdefault(ticker, []).append(
                Bar(
                    open=close * 0.995,
                    high=close * 1.01,
                    low=close * 0.99,
                    close=close,
                    volume=1_000_000.0,
                    timestamp=self.as_of,
                )
            )

    def get_bars(self, ticker, start, end=None, resolution=None, format="dataframe", **kwargs):
        end = self.as_of if end is None else end
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("start and end must be timezone-aware UTC.")
        if end > self.as_of:
            raise ValueError("end must not be later than as_of.")
        series = self.history.get(ticker, [])
        return [bar for bar in series if start <= bar.timestamp <= end]

    def latest_bar(self, ticker, resolution=None):
        series = self.history.get(ticker, [])
        return series[-1] if series else None

    def latest_price(self, ticker):
        bar = self.latest_bar(ticker)
        return None if bar is None else bar.close


@dataclass
class SimplePortfolioView:
    cash: float
    held: dict[str, Position] = field(default_factory=dict)
    realized_pnl: float = 0.0

    @property
    def invested_value(self) -> float:
        return sum(position.market_value for position in self.held.values())

    @property
    def total_equity(self) -> float:
        return self.cash + self.invested_value

    def positions(self):
        return dict(self.held)

    def position(self, symbol):
        return self.held.get(symbol)

    def quantity(self, symbol):
        position = self.held.get(symbol)
        return position.quantity if position is not None else 0.0

    def weight(self, symbol):
        if self.total_equity == 0:
            return 0.0
        position = self.held.get(symbol)
        return position.market_value / self.total_equity if position is not None else 0.0

    def has_position(self, symbol):
        return symbol in self.held

    def pending_orders(self, symbol=None):
        return ()

    def apply(self, actions, prices: dict[str, float]) -> None:
        """Mutate holdings/cash to reflect `actions`, using `prices` for fills."""
        from investment_platform_core import ActionType, TradeAction

        for action in actions:
            if not isinstance(action, TradeAction):
                continue
            price = prices[action.symbol]
            if action.action_type == ActionType.BUY:
                budget = action.budget if action.budget is not None else action.quantity * price
                quantity = budget / price if action.budget is not None else action.quantity
                cost = quantity * price
                if cost > self.cash + 1e-6:
                    continue
                self.cash -= cost
                existing = self.held.get(action.symbol)
                total_quantity = quantity + (existing.quantity if existing else 0.0)
                self.held[action.symbol] = Position(
                    symbol=action.symbol,
                    quantity=total_quantity,
                    avg_entry_price=price,
                    market_price=price,
                    market_value=total_quantity * price,
                    unrealized_pnl=0.0,
                )
            elif action.action_type == ActionType.SELL:
                existing = self.held.get(action.symbol)
                if existing is None:
                    continue
                quantity = min(action.quantity, existing.quantity)
                self.cash += quantity * price
                remaining = existing.quantity - quantity
                if remaining <= 1e-9:
                    del self.held[action.symbol]
                else:
                    self.held[action.symbol] = Position(
                        symbol=action.symbol,
                        quantity=remaining,
                        avg_entry_price=existing.avg_entry_price,
                        market_price=price,
                        market_value=remaining * price,
                        unrealized_pnl=0.0,
                    )

    def mark(self, prices: dict[str, float]) -> None:
        for symbol, position in list(self.held.items()):
            price = prices.get(symbol, position.market_price)
            self.held[symbol] = Position(
                symbol=symbol,
                quantity=position.quantity,
                avg_entry_price=position.avg_entry_price,
                market_price=price,
                market_value=position.quantity * price,
                unrealized_pnl=(price - position.avg_entry_price) * position.quantity,
            )


def synthetic_price_path(n: int, *, start: float = 100.0, seed: int = 0) -> list[float]:
    """A deterministic price path with a trend regime, a choppy regime and a
    mean-reverting regime, long enough to exercise warm-up, entries and
    exits for trend, breakout, mean-reversion and vol-targeting policies.
    """
    prices = []
    price = start
    for i in range(n):
        phase = i / max(n - 1, 1)
        if phase < 0.4:
            drift, amplitude = 0.0015, 0.004
        elif phase < 0.7:
            drift, amplitude = -0.0005, 0.015
        else:
            drift, amplitude = -0.001, 0.006
        noise = amplitude * math.sin(i * 0.9) + amplitude * 0.3 * math.sin(i * 0.37 + seed)
        price = max(price * (1 + drift + noise), 0.01)
        prices.append(round(price, 4))
    return prices


def utc_series(n: int, start: datetime | None = None) -> list[datetime]:
    start = start or datetime(2020, 1, 1, tzinfo=timezone.utc)
    return [start + timedelta(days=i) for i in range(n)]
