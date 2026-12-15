# Time-Series Momentum

**Family:** Momentum · **Tickers:** any single ticker · **Status:** Runnable (OHLCV close)

## Method

Absolute (time-series) momentum: at each rebalance point, compute the
total return of the ticker over the trailing `lookback_bars` bars. If that
return is positive, hold a full position; if it is zero or negative, hold
cash. Rebalancing is checked only every `rebalance_every` bars to limit
turnover, matching the monthly-rebalance convention used in the source
paper's tests.

## Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `lookback_bars` | `int` | `252` | Trailing window, in bars, for the total-return sign (default ~12 months of daily bars). |
| `rebalance_every` | `int` | `21` | Bars between rebalance checks (default ~1 trading month). |

## Assumptions

- Single ticker per instance; the signal is the asset's own trailing
  return, not a cross-sectional ranking.
- Full position or full cash -- no partial sizing or leverage.
- Entries/exits execute at the deciding bar's close.

## Limitations

- A long-only implementation: the original paper also times short
  exposure on negative momentum, which this policy does not take (the
  platform's buy/sell actions here only enter and exit a long).
- `lookback_bars` fixed for the instance's life; no adaptive lookback.
- Like any trend/momentum rule, it is exposed to momentum crashes --
  sharp reversals after a sustained trend (e.g. 2009 turns) before the
  next rebalance can re-evaluate the signal.
- No volatility scaling; see `volatility-managed-trend` in this library
  for that extension.

## References

- Moskowitz, T. J., Ooi, Y. H., & Pedersen, L. H. (2012). *Time Series
  Momentum*. Journal of Financial Economics, 104(2), 228-250.

## Develop and test

```bash
uv sync
uv run pytest
```

## Risk note

Educational implementation of a published momentum rule, not investment
advice. A backtest on historical data does not establish future
performance; fees, slippage and taxes can materially change outcomes.
