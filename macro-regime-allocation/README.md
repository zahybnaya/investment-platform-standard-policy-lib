# Macro Regime Allocation

**Family:** Macro · **Tickers:** a basket of 2+ · **Status:** Placeholder -- needs macroeconomic series

## Method (intended)

Allocates across a basket (e.g. equity vs. defensive/bond-proxy tickers)
based on a macro regime classification: a steepening/inverted yield
curve (10y-2y spread, a well-documented recession leading indicator), the
ISM/PMI manufacturing index (expansion vs. contraction), and inflation
surprises (CPI releases vs. consensus). The intended policy would shift
weight toward growth-sensitive tickers in an expansionary regime and
toward defensive ones when the yield curve inverts or PMI signals
contraction.

## Data needed

**Macroeconomic series**, not per-ticker price data: the 10y-2y Treasury
yield spread, the ISM/PMI index level, and CPI surprise (actual vs.
consensus), typically released monthly. This is categorically different
from the per-ticker OHLCV bars this platform's `DataManager` registers
today -- these series apply to the whole allocation decision, not to any
one ticker. See `MANIFEST.json`'s `info.required_data`.

## Status: Placeholder -- needs macroeconomic series

The constructor raises `PlaceholderDataUnavailable` immediately, naming
the missing data, rather than running on a silent default or fallback.

## Parameters (declared, not yet runnable)

| Name | Type | Default | Description |
|---|---|---|---|
| `rebalance_every` | `int` | `21` | Bars between rebalance checks. |

## Assumptions and limitations (once data is available)

- Macro series are released on their own (often monthly) schedule, not
  daily like price bars -- the platform's instance/data model, built
  around a per-ticker `bar_size`, would need a way to feed a single
  non-ticker-keyed series into a policy's `decide`, which the current
  manifest `data` contract does not express at all (see
  `required_data.description`).
- Macro regime classification is itself a modeling choice (threshold
  rules vs. a fitted regime model); the published literature does not
  agree on one canonical rule, so any implementation embeds a specific,
  debatable choice.
- Macro releases are revised after initial publication; a real backtest
  would need point-in-time vintages of each series to avoid look-ahead
  bias from using later-revised figures.

## References

- Estrella, A., & Mishkin, F. S. (1998). *Predicting U.S. Recessions:
  Financial Variables as Leading Indicators*. Review of Economics and
  Statistics, 80(1), 45-61.
- Ilmanen, A. (2011). *Expected Returns: An Investor's Guide to
  Harvesting Market Rewards*. Wiley.

## Develop and test

```bash
uv sync
uv run pytest
```

Tests confirm the policy refuses to construct or run, naming the missing
data, rather than that it produces any trading signal.
