# Volatility-Managed Trend

**Family:** Trend following (volatility-managed) · **Tickers:** any single ticker · **Status:** Runnable (OHLCV close)

## Method

Applies Moreira & Muir's volatility-managed-portfolio insight to a plain
SMA trend signal. The trend direction is binary -- long when the close is
above its `window`-bar SMA, flat otherwise -- but *how much* to hold when
long is scaled inversely to trailing realized volatility
(`vol_lookback_bars` daily returns, annualized), targeting a fixed
`target_vol`. In calm markets the position approaches full size; in
volatile ones it shrinks, which the paper's central finding says raises
risk-adjusted returns relative to a constant-weight version of the same
signal. A `rebalance_band` avoids rebalancing on every small drift in the
target weight.

## Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `window` | `int` | `200` | SMA lookback window, in bars. |
| `target_vol` | `float` | `0.15` | Target annualized volatility (e.g. `0.15` = 15%). |
| `vol_lookback_bars` | `int` | `20` | Bars used to estimate trailing realized volatility. |
| `rebalance_band` | `float` | `0.1` | Minimum change in target weight before rebalancing. |

## Assumptions

- Single ticker, long-only, no leverage: target weight is capped at `1.0`
  even when realized volatility is far below target.
- Realized volatility is estimated from simple daily returns (no
  decay-weighting, no GARCH).
- Entries/exits trade toward the target weight using available cash or
  held quantity; partial fills (less than the full target weight) can
  occur if cash is insufficient.

## Limitations

- Volatility targeting reduces exposure in volatile markets, which is
  often *after* a drawdown has already started (volatility is reactive,
  not predictive) -- it manages ongoing risk, not tail risk at the onset
  of a shock.
- The `window`/SMA trend signal itself has all the usual trend-following
  limitations (whipsaw in range-bound markets).
- No shorting: `target_weight` is `0` on a bearish signal, not negative.

## References

- Moreira, A., & Muir, T. (2017). *Volatility-Managed Portfolios*. Journal
  of Finance, 72(4), 1611-1644.

## Develop and test

```bash
uv sync
uv run pytest
```

## Risk note

Educational implementation of a published volatility-targeting approach,
not investment advice. A backtest on historical data does not establish
future performance.
