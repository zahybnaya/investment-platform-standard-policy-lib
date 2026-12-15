# Dual Momentum

**Family:** Momentum · **Tickers:** a basket of 2+ (`per_instance: {"min": 2}`, `constructor_arg: "tickers"`)
**Status:** Runnable (OHLCV close)

## Method

Gary Antonacci's dual momentum, generalized to an arbitrary basket:

1. **Relative momentum** ranks the basket's tickers by trailing total
   return over `lookback_bars` and picks the top performer.
2. **Absolute momentum** gates that pick: it is only held if its own
   trailing return is positive. If it is negative, the instance holds no
   position at all (there is no defensive asset slot here -- this is the
   simplified single-basket version; a GEM-style "equity vs. bond vs.
   cash" rotation would configure the bond/cash proxy as one of the
   basket's own tickers).

Checked and rebalanced only every `rebalance_every` bars.

## Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `lookback_bars` | `int` | `252` | Trailing window, in bars, for both the ranking and the sign test. |
| `rebalance_every` | `int` | `21` | Bars between rebalance checks. |

## Assumptions

- All basket tickers share the same `bar_size`/history requirements.
- Exactly one position at a time (the current winner), or cash.
- Sells (rotating out of the old winner) and the buy (into the new one)
  are issued in the same decision; the platform settles them in order,
  so the buy's budget reflects cash available *before* that tick's sells
  clear, not after.

## Limitations

- Single-asset exposure: no partial/blended allocation across the top N
  performers.
- A long-only implementation: no short defensive hedge when every
  ticker's absolute momentum is negative, only "go to cash".
- Like any momentum strategy, it is exposed to momentum crashes and to
  whipsaw around the absolute-momentum sign at the rebalance boundary.

## References

- Antonacci, G. (2014). *Dual Momentum Investing: An Innovative Strategy
  for Higher Returns with Lower Risk*. McGraw-Hill.

## Develop and test

```bash
uv sync
uv run pytest
```

## Risk note

Educational implementation of a published momentum rule, not investment
advice. A backtest on historical data does not establish future
performance.
