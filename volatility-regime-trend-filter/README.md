# Volatility-Regime Trend Filter

**Family:** Trend following (regime-gated) · **Tickers:** any single ticker · **Status:** Runnable (OHLCV close)

## Method

Trend-following's well-documented weakness is the high-volatility, sharp
mean-reverting regime (crash and snap-back periods), where a lagging
trend signal whipsaws. This policy adds a simple regime gate on top of an
SMA trend filter: it computes trailing realized volatility
(`vol_lookback_bars`-bar rolling standard deviation of returns) over a
history of `regime_window` bars, ranks the current volatility reading
against that history, and only takes the trend signal when current
volatility is **below** the `high_vol_percentile` cutoff of its own
recent history. In the high-vol regime (at or above that cutoff), the
instance holds no position regardless of the trend signal's direction.

This is a simplified, computationally cheap substitute for a formal
Markov regime-switching model -- it ranks current vol against a rolling
empirical distribution rather than fitting latent regime states.

## Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `trend_window` | `int` | `200` | SMA lookback window, in bars. |
| `vol_lookback_bars` | `int` | `20` | Bars used to estimate each day's trailing realized volatility. |
| `regime_window` | `int` | `252` | Bars of volatility history used to estimate the regime percentile. |
| `high_vol_percentile` | `float` | `0.75` | Percentile of trailing volatility above which the regime is considered high-vol. |

## Assumptions

- Single ticker, long-only, binary (full position or flat).
- The volatility percentile is recomputed from scratch on every decision
  from the available close history (no persisted/incremental state).
- "High-vol regime" is purely a rank against the ticker's own trailing
  history, not an absolute volatility level -- the cutoff adapts per
  ticker and over time.

## Limitations

- A percentile-of-trailing-history regime classifier is itself lagging:
  it only recognizes a volatility spike once enough high-vol bars have
  accumulated to move the ranking, not at the spike's onset.
- `regime_window` and `high_vol_percentile` are fixed for the instance's
  life.
- Being flat during every high-vol period also means missing any sharp
  V-shaped recovery that begins while volatility is still elevated.

## References

- Hamilton, J. D. (1989). *A New Approach to the Economic Analysis of
  Nonstationary Time Series and the Business Cycle*. Econometrica, 57(2),
  357-384.
- Kritzman, M., Page, S., & Turkington, D. (2012). *Regime Shifts:
  Implications for Dynamic Strategies*. Financial Analysts Journal,
  68(3), 22-39.

## Develop and test

```bash
uv sync
uv run pytest
```

## Risk note

Educational implementation combining two published ideas (trend
following and volatility-regime gating), not investment advice. A
backtest on historical data does not establish future performance.
