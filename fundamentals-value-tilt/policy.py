from __future__ import annotations

from collections.abc import Sequence

from investment_platform_core import ActionSpace, BaseAction, State


class PlaceholderDataUnavailable(RuntimeError):
    """Raised because this policy needs data this platform does not yet
    register. See MANIFEST.json's `info.required_data` for exactly what.
    """


class Policy:
    """Placeholder: a fundamentals value tilt (cheap-vs-expensive by
    valuation multiples). Needs company fundamentals data -- a data kind
    this platform's DataManager does not register today (only OHLCV bars
    are registered). Refuses immediately rather than running on a
    fallback or default.
    """

    name = "FundamentalsValueTilt"

    def __init__(self, rebalance_every: int = 63) -> None:
        raise PlaceholderDataUnavailable(
            f"{self.name} requires fundamentals data (trailing P/E, price-to-book, "
            "EV/EBITDA) per ticker, which this platform's DataManager does not "
            "register. See MANIFEST.json info.required_data. This policy is a "
            "placeholder until that data kind is supported."
        )

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        raise PlaceholderDataUnavailable(f"{self.name} cannot run: see __init__.")
