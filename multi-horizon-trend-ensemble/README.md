# Multi-Horizon Trend Ensemble

**Family:** Momentum (ensemble) · **Tickers:** any single ticker · **Status:** Runnable (OHLCV close)

## Method

Rather than betting on one lookback window, this policy votes across
several. For each window in `horizons` (short, medium and long, by
default `20,60,120,252` bars -- roughly 1, 3, 6 and 12 months of daily
data), it takes the sign of the trailing return (`+1` up, `-1` down, `0`
flat) and averages the votes into a score in `[-1, 1]`. It buys when the
score clears `vote_threshold` (a majority of horizons agree the trend is
up) and sells when it falls to `-vote_threshold`. Averaging across
horizons is the practical form of the finding, documented across a
century of trend-following returns, that combining multiple lookback
speeds is more robust than any single one.

## Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `horizons` | `str` | `"20,60,120,252"` | Comma-separated lookback windows, in bars, at least 2, each a positive integer. (Core's manifest parameter types don't include a list, so this is a comma-separated string parsed internally.) |
| `vote_threshold` | `float` | `0.5` | Minimum net vote fraction in `[-1, 1]` required to act. |

## Assumptions

- Single ticker, long-only, binary (full position or flat).
- Each horizon's vote is weighted equally; there is no horizon-specific
  weighting by, e.g., its own historical Sharpe.
- `horizons` is fixed for the instance's life -- changing it requires a
  new instance.

## Limitations

- A majority vote can still mask real disagreement between horizons
  (e.g. short-term down, long-term up averaging to a weak signal near
  the threshold) and flip on a single horizon's vote near expiry.
- Equal weighting ignores that different horizons have historically had
  different risk-adjusted performance.
- Like any trend signal, it lags the underlying price move and is
  exposed to momentum-crash dynamics.

## References

- Hurst, B., Ooi, Y. H., & Pedersen, L. H. (2017). *A Century of Evidence
  on Trend-Following Investing*. Journal of Portfolio Management, 44(1),
  15-29.

## Develop and test

```bash
uv sync
uv run pytest
```

## Risk note

Educational implementation of a published ensemble-momentum idea, not
investment advice. A backtest on historical data does not establish
future performance.
