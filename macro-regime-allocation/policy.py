from __future__ import annotations

from collections.abc import Sequence

from investment_platform_core import ActionSpace, BaseAction, State


class PlaceholderDataUnavailable(RuntimeError):
    """Raised because this policy needs data this platform does not yet
    register. See MANIFEST.json's `info.required_data` for exactly what.
    """


class Policy:
    """Placeholder: allocates across a basket based on a macro regime
    (yield curve slope, ISM/PMI, inflation surprises). Needs
    macroeconomic series -- a data kind this platform's DataManager does
    not register today. Refuses immediately rather than running on a
    fallback or default.
    """

    name = "MacroRegimeAllocation"

    def __init__(self, tickers: list[str], rebalance_every: int = 21) -> None:
        raise PlaceholderDataUnavailable(
            f"{self.name} requires macroeconomic series (yield-curve slope, "
            "ISM/PMI, inflation surprises), which this platform's DataManager "
            "does not register. See MANIFEST.json info.required_data. This "
            "policy is a placeholder until that data kind is supported."
        )

    def decide(self, state: State, action_space: ActionSpace) -> Sequence[BaseAction]:
        raise PlaceholderDataUnavailable(f"{self.name} cannot run: see __init__.")
