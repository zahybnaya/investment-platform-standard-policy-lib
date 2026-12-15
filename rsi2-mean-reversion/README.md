# RSI(2) Mean Reversion

**Family:** Mean reversion · **Tickers:** any single ticker · **Status:** Runnable (OHLCV close)

## Method

Larry Connors and Cesar Alvarez's short-term RSI(2) rule: "buy the dip in
an uptrend." A 2-bar RSI (default) is a very fast oscillator that swings
to its extremes within a few bars of any short-term move. The policy buys
when (a) price is above its long-term `trend_filter_window` SMA (the
uptrend filter, without which RSI(2) dips are just "catching a falling
knife") and (b) RSI(`rsi_period`) is below `buy_threshold` (an oversold
short-term pullback). It exits once RSI rebounds above `sell_threshold`.

## Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `rsi_period` | `int` | `2` | RSI lookback period, in bars. |
| `buy_threshold` | `float` | `10.0` | RSI level below which a dip is considered oversold. |
| `sell_threshold` | `float` | `70.0` | RSI level above which the position is exited. |
| `trend_filter_window` | `int` | `200` | SMA window; only buy dips while price is above this SMA. |

## Assumptions

- RSI here uses the simple (unsmoothed) average of gains/losses over the
  window, not Wilder's original exponential smoothing -- a common, simpler
  variant with similar short-horizon behavior.
- Single ticker, long-only; one position at a time.
- Full-cash entries, full-quantity exits.

## Limitations

- A very fast oscillator reacts to noise as readily as to a genuine
  short-term reversal; expect frequent, small trades.
- The uptrend filter does not prevent losses when the broader uptrend
  itself breaks -- RSI(2) can keep flashing "oversold" through a sustained
  decline below the SMA, at which point the filter (correctly) stops new
  entries, but an open position bought just before the break is not
  separately stopped out.
- No position sizing beyond full cash / full exit.

## References

- Connors, L., & Alvarez, C. (2008). *Short Term Trading Strategies That
  Work*. TradingMarkets Publishing Group.

## Develop and test

```bash
uv sync
uv run pytest
```

## Risk note

Educational implementation of a published short-term trading rule, not
investment advice. A backtest on historical data does not establish
future performance.
