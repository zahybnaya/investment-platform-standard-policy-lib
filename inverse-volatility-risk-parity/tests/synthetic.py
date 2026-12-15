"""Minimal synthetic State/MarketView/PortfolioView for this policy's tests.

Deliberately self-contained (duplicated across sibling policy projects
rather than shared) so each project folder stays independently importable,
per the platform's "one importable policy project per folder" contract.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from investment_platform_core import Bar, Position, State


@dataclass
class SyntheticMarketView:
    as_of: datetime
    bars: dict[str, list[Bar]] = field(default_factory=dict)
    default_resolution: str = "1d"

    def get_bars(self, ticker, start, end=None, resolution=None, format="dataframe", **kwargs):
        end = self.as_of if end is None else end
        series = self.bars.get(ticker, [])
        return [bar for bar in series if bar.timestamp is not None and start <= bar.timestamp <= end]

    def latest_bar(self, ticker, resolution=None):
        series = self.bars.get(ticker, [])
        return series[-1] if series else None

    def latest_price(self, ticker):
        bar = self.latest_bar(ticker)
        return None if bar is None else bar.close


@dataclass
class SyntheticPortfolioView:
    cash: float
    invested_value: float = 0.0
    realized_pnl: float = 0.0
    held: dict[str, Position] = field(default_factory=dict)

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


def utc(*args, **kwargs) -> datetime:
    return datetime(*args, tzinfo=timezone.utc, **kwargs)


def bar(close: float, timestamp: datetime, volume: float | None = 1_000_000.0) -> Bar:
    return Bar(
        open=close * 0.99,
        high=close * 1.01,
        low=close * 0.98,
        close=close,
        volume=volume,
        timestamp=timestamp,
    )


def held_position(symbol: str, quantity: float, price: float) -> Position:
    return Position(
        symbol=symbol,
        quantity=quantity,
        avg_entry_price=price,
        market_price=price,
        market_value=quantity * price,
        unrealized_pnl=0.0,
    )


def make_state(
    as_of: datetime,
    closes: dict[str, float],
    cash: float,
    held: dict[str, Position] | None = None,
) -> State:
    bars = {ticker: [bar(close, as_of)] for ticker, close in closes.items()}
    held = held or {}
    invested_value = sum(position.market_value for position in held.values())
    return State(
        as_of=as_of,
        market=SyntheticMarketView(as_of=as_of, bars=bars),
        portfolio=SyntheticPortfolioView(cash=cash, invested_value=invested_value, held=held),
    )
