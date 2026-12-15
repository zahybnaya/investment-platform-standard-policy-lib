# Donchian Breakout

**Family:** Trend following (breakout) · **Tickers:** any single ticker
**Status:** Runnable (OHLCV high/low/close)

## Method

The Donchian channel breakout, the entry/exit mechanic behind the
original "Turtle Trading" system. Buys on a close above the highest high
of the prior `entry_window` bars (a new high breakout); once held, exits
on a close below the lowest low of the prior `exit_window` bars (a new
low breakdown). Using a shorter exit window than entry window (the
classic 20/10 split used here as defaults) lets winners run further than
losers before the signal reverses.

This is mechanically distinct from an SMA trend filter (see
`trend-following`): it reacts to new price extremes rather than a lagging
average, so it tends to enter trends earlier but can also whipsaw on
short-lived range breaks.

## Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `entry_window` | `int` | `20` | Bars defining the entry breakout high. |
| `exit_window` | `int` | `10` | Bars defining the exit breakdown low. |

## Assumptions

- Single ticker, long-only.
- The breakout/breakdown comparison uses the *prior* bars' high/low,
  never the current bar's own high/low, to avoid an intraday look-ahead.
- Full-cash entries, full-quantity exits; no partial sizing or
  volatility-based position sizing (the real Turtle system sized by
  average true range -- this policy omits that for simplicity).

## Limitations

- Prone to false breakouts in choppy, low-volatility ranges -- a known
  weakness of channel-breakout systems without a volatility filter.
- No stop-loss distinct from the exit channel; a sharp reversal after
  entry is only caught once price closes below the `exit_window` low.
- Requires `high`/`low` data, not just `close`.

## References

- Dennis, R., & Eckhardt, W. (1983). The original Turtle Trading system
  (unpublished trading rules, later widely documented).
- Faith, C. M. (2007). *Way of the Turtle: The Secret Methods that Turned
  Ordinary People into Legendary Traders*. McGraw-Hill.

## Develop and test

```bash
uv sync
uv run pytest
```

## Risk note

Educational implementation of a published breakout system, not investment
advice. A backtest on historical data does not establish future
performance.
