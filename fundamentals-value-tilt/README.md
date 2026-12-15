# Fundamentals Value Tilt

**Family:** Value · **Tickers:** a basket of 2+ · **Status:** Placeholder -- needs fundamentals data

## Method (intended)

A cross-sectional value tilt across a basket: rank tickers by a composite
of valuation multiples (trailing P/E, price-to-book, EV/EBITDA) and
overweight the cheapest, underweight the most expensive, rebalanced on a
quarterly-ish schedule (matching typical fundamentals reporting cadence).
This is the canonical Fama-French value factor construction, generalized
to a basket of tradeable tickers rather than a full cross-section.

## Data needed

Company **fundamentals** per ticker -- trailing P/E, price-to-book,
EV/EBITDA -- updated roughly quarterly. This is not OHLCV market data, and
this platform's `DataManager` registry does not register fundamentals
today; only price/volume bars are registered. See
`MANIFEST.json`'s `info.required_data` for the exact declared need.

## Status: Placeholder -- needs fundamentals data

The constructor raises `PlaceholderDataUnavailable` immediately, naming
the missing data, rather than running on a silent default or fallback.
This policy exists to record a concrete future data requirement for the
platform, not to be run as-is.

## Parameters (declared, not yet runnable)

| Name | Type | Default | Description |
|---|---|---|---|
| `rebalance_every` | `int` | `63` | Bars between rebalance checks (~1 trading quarter). |

## Assumptions and limitations (once data is available)

- Valuation multiples alone are a simple value signal; a production
  version would normalize by sector/industry (value in energy and value
  in tech are not directly comparable) and likely combine with a quality
  screen (Fama-French's value factor is well known to have long,
  multi-year drawdowns relative to growth without one).
- Quarterly fundamentals updates mean the signal is stale between filing
  dates; point-in-time data (not restated figures) would be required to
  avoid look-ahead bias in a real backtest.

## References

- Fama, E. F., & French, K. R. (1992). *The Cross-Section of Expected
  Stock Returns*. Journal of Finance, 47(2), 427-465.
- Fama, E. F., & French, K. R. (1993). *Common Risk Factors in the
  Returns on Stocks and Bonds*. Journal of Financial Economics, 33(1),
  3-56.
- Asness, C. S., Moskowitz, T. J., & Pedersen, L. H. (2013). *Value and
  Momentum Everywhere*. Journal of Finance, 68(3), 929-985.

## Develop and test

```bash
uv sync
uv run pytest
```

Tests confirm the policy refuses to construct or run, naming the missing
data, rather than that it produces any trading signal.
