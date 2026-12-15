# KAMA Trend

**Family:** Trend following (adaptive) · **Tickers:** any single ticker · **Status:** Runnable (OHLCV close)

## Method

Perry Kaufman's Adaptive Moving Average (KAMA), used as a drop-in
replacement for the fixed-window SMA in `trend-following`. KAMA computes
an efficiency ratio over `er_period` bars -- net directional change
divided by total path length -- that is close to `1` in a clean trend and
close to `0` in a choppy, directionless market. That ratio scales the
moving average's smoothing constant between a `fast_period`-equivalent
EMA (tight, responsive) in a strong trend and a `slow_period`-equivalent
EMA (wide, sluggish) in chop. The policy holds a full position while
price is above KAMA and goes to cash at or below it -- the same binary
rule as `trend-following`, but the line it compares against widens
automatically in range-bound conditions instead of staying fixed,
directly addressing that policy's whipsaw weakness.

## Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `er_period` | `int` | `10` | Efficiency-ratio lookback period, in bars. |
| `fast_period` | `int` | `2` | Fastest EMA period KAMA can approach in a strongly trending market. |
| `slow_period` | `int` | `30` | Slowest EMA period KAMA can approach in a choppy market. |

## Assumptions

- KAMA is recomputed from the full available close history on every
  decision (stateless, deterministic) rather than carried incrementally
  bar-to-bar; results are identical either way for a fixed `er_period`
  seed point, but recomputation is simpler to reason about and test.
- Single ticker, long-only, full-cash entries and full-quantity exits.

## Limitations

- Still a lagging indicator: it reacts to the efficiency ratio of *past*
  bars, so it adapts after a regime change starts, not before.
- `er_period`/`fast_period`/`slow_period` are fixed for the instance's
  life; no further adaptation of those meta-parameters.
- In a trend that reverses sharply right after KAMA has tightened (high
  efficiency ratio), the tightened average can still lag enough to give
  back a meaningful move before the exit triggers.

## References

- Kaufman, P. J. (1995). *Smarter Trading: Improving Performance in
  Changing Markets*. McGraw-Hill.

## Develop and test

```bash
uv sync
uv run pytest
```

## Risk note

Educational implementation of a published adaptive-indicator technique,
not investment advice. A backtest on historical data does not establish
future performance.
