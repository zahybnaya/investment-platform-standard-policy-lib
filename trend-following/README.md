# Trend Following

**Family:** Trend following · **Tickers:** any single ticker (`tickers.supported: "*"`, `per_instance: 1`)
**Status:** Runnable (OHLCV `close` only)

## Method

A simple moving-average (SMA) trend filter, the canonical implementation of
price-based trend following. The policy tracks a rolling SMA of `window`
closes. It holds a full position whenever the latest close is above the
SMA, and moves fully to cash whenever the close is at or below the SMA.
During the warm-up period (fewer than `window` closes observed) it stays in
cash and issues no orders.

This is the same strategy originally published as the standalone
[`trend-following-policy`](https://github.com/zahybnaya/trend-following-policy)
repository, copied into this library and ported from its original
`decide(state, action_space) -> BaseAction` / `state.current_prices` API to
the current Core contract (`decide(...) -> Sequence[BaseAction]`,
`state.market`, `state.portfolio`).

## Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `window` | `int` | `200` | SMA lookback window, in bars. Must be a positive integer. |

## Assumptions

- Decisions use the bar's close; the backtest and live runner both assume a
  fill at that close.
- Exactly one ticker per instance. The policy reads
  `action_space.ticker_set` and does not accept a ticker constructor
  argument.
- Entries use all available cash (`state.portfolio.cash`); exits sell the
  full held quantity. There is no partial sizing, stop-loss, or
  take-profit.

## Limitations

- A lagging-indicator trend filter whips back and forth in sideways,
  range-bound markets, generating round-trip losses from fees/slippage
  without a large directional move to recoup them.
- No volatility targeting or position sizing: it is binary (fully in or
  fully in cash), so drawdowns during a trending reversal are not damped.
- `window` is fixed for the life of the instance; it does not adapt to
  changing volatility or regime.

## References

- Moskowitz, T. J., Ooi, Y. H., & Pedersen, L. H. (2012). *Time Series
  Momentum*. Journal of Financial Economics, 104(2), 228-250.
- Faber, M. T. (2007). *A Quantitative Approach to Tactical Asset
  Allocation*. Journal of Wealth Management -- the widely cited
  10-month-SMA timing rule this policy generalizes.

## Develop and test

```bash
uv sync
uv run pytest
```

`tests/test_policy.py` covers constructor validation, warm-up (no trades
until `window` closes are observed), entry above the SMA, exit at/below the
SMA, and single-ticker enforcement.

## Risk note

Educational implementation of a widely published trend-following rule, not
investment advice or a recommendation to trade. Past performance in a
backtest does not predict future results; fees, slippage, and taxes can
materially change outcomes.
