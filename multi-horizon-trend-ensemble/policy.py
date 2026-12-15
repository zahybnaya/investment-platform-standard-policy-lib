from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from numbers import Real

from investment_platform_core import ActionSpace, BaseAction, State


def _parse_horizons(horizons: str) -> tuple[int, ...]:
    if not isinstance(horizons, str) or not horizons.strip():
        raise ValueError("horizons must be a non-empty comma-separated list of positive integers.")
    parts = [part.strip() for part in horizons.split(",") if part.strip()]
    try:
        values = tuple(int(part) for part in parts)
    except ValueError as error:
        raise ValueError(f"horizons must contain only integers, got {horizons!r}.") from error
    if len(values) < 2 or any(value < 1 for value in values) or len(set(values)) != len(values):
        raise ValueError("horizons must list at least 2 unique positive integers.")
    return values


class Policy:
    """Multi-horizon trend ensemble: votes the sign of trailing returns
    across several lookback windows rather than committing to one fixed
    window, reducing single-horizon whipsaw risk.
    """

    name = "MultiHorizonTrendEnsemble"

    def __init__(self, horizons: str = "20,60,120,252", vote_threshold: float = 0.5) -> None:
        self.horizons = _parse_horizons(horizons)
        if isinstance(vote_threshold, bool) or not isinstance(vote_threshold, Real) or not (0 < vote_threshold <= 1):
            raise ValueError("vote_threshold must be a number strictly between 0 (exclusive) and 1 (inclusive).")
        self.vote_threshold = float(vote_threshold)

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        if len(action_space.ticker_set) != 1:
            raise ValueError(
                f"{self.name} trades exactly one ticker; received {action_space.ticker_set!r}."
            )
        ticker = action_space.ticker_set[0]
        max_horizon = max(self.horizons)
        bars = state.market.get_bars(
            ticker, start=state.as_of - timedelta(days=max_horizon * 2 + 10), end=state.as_of
        )
        if len(bars) <= max_horizon:
            return []
        closes = [b.close for b in bars]
        current = closes[-1]

        votes = []
        for horizon in self.horizons:
            past = closes[-1 - horizon]
            if current > past:
                votes.append(1)
            elif current < past:
                votes.append(-1)
            else:
                votes.append(0)
        score = sum(votes) / len(votes)

        held = state.portfolio.has_position(ticker)
        if score >= self.vote_threshold and not held:
            cash = state.portfolio.cash
            if cash > 0:
                return [action_space.actions["buy"].for_symbol(ticker).with_budget(cash)]
        elif score <= -self.vote_threshold and held:
            quantity = state.portfolio.quantity(ticker)
            if quantity > 0:
                return [action_space.actions["sell"].for_symbol(ticker).with_quantity(quantity)]
        return []
