# Bollinger Mean Reversion

**Family:** Mean reversion · **Tickers:** any single ticker · **Status:** Runnable (OHLCV close)

## Method

Classic Bollinger Band mean reversion. Computes an SMA of `window` closes
and bands at `+/- num_std` standard deviations of that same window. Buys
when the close drops below the lower band (a statistically unusual move
down, assumed to revert); exits once the close reverts back up to at
least the middle band (the SMA itself), not all the way to the upper
band -- a conservative exit that books the reversion rather than betting
on a further run to the top band.

## Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `window` | `int` | `20` | SMA/band lookback window, in bars. |
| `num_std` | `float` | `2.0` | Number of standard deviations for the lower band. |

## Assumptions

- Single ticker, long-only; no symmetric short on an upper-band touch.
- Volatility (the band width) is the simple sample standard deviation of
  the same `window` closes used for the mean -- no separate, longer
  volatility estimate.
- Full-cash entries, full-quantity exits.

## Limitations

- Mean reversion indicators trade *against* the prevailing trend, so a
  genuine regime change (not a statistical fluke) produces a string of
  early, losing entries as the lower band keeps getting breached on the
  way down.
- No trend filter: unlike `rsi2-mean-reversion` in this library, this
  policy does not require an underlying uptrend before buying dips.
- Band width based on a short window can itself be unstable in low
  liquidity or around earnings/news gaps.

## References

- Bollinger, J. (2001). *Bollinger on Bollinger Bands*. McGraw-Hill.

## Develop and test

```bash
uv sync
uv run pytest
```

## Risk note

Educational implementation of a widely published indicator, not
investment advice. A backtest on historical data does not establish
future performance.
