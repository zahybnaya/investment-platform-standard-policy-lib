# Inverse-Volatility Risk Parity

**Family:** Risk parity · **Tickers:** a fixed basket of 2+ (`per_instance: {"min": 2}`, `constructor_arg: "tickers"`)
**Status:** Runnable (OHLCV close)

## Method

A simplified risk-parity allocation: at each rebalance point, estimate
each basket ticker's trailing realized volatility over
`vol_lookback_bars` daily returns, then weight each ticker proportional
to the inverse of its volatility (`1/vol_i / sum(1/vol_j)`). A low-vol
asset gets a larger capital weight than a high-vol one, so each
contributes roughly equal risk rather than equal dollars -- unlike an
equal-weight basket, which is implicitly dominated by its most volatile
members. A `rebalance_band` skips rebalancing a ticker whose weight has
drifted only slightly from target, to limit turnover.

## Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `vol_lookback_bars` | `int` | `60` | Bars used to estimate each ticker's trailing realized volatility. |
| `rebalance_every` | `int` | `21` | Bars between rebalance checks. |
| `rebalance_band` | `float` | `0.05` | Minimum per-ticker weight drift before rebalancing that ticker. |

## Assumptions

- All basket tickers trade together (the platform runs a basket as one
  instance); `tickers` is fixed for the instance's life.
- Volatility is the simple trailing standard deviation of daily returns
  -- this is **inverse-volatility weighting**, a simplified proxy for true
  risk parity, which would additionally account for pairwise
  correlations between basket members. With correlated assets, this
  policy understates concentration risk relative to full risk parity.
- Rebalance sells are issued before buys in the same decision so their
  proceeds can fund that tick's buys; the buy budgets are scaled down if
  available cash plus sell proceeds can't cover every target increase.

## Limitations

- Ignores correlation structure between assets -- two highly correlated
  low-vol assets still each get a large weight, concentrating risk the
  simple inverse-vol formula doesn't see.
- Volatility estimated from a single fixed lookback; no decay-weighting
  or regime adjustment.
- No leverage: weights sum to 1.0 of total equity, never more.

## References

- Qian, E. (2005). *Risk Parity Portfolios: Efficient Portfolios Through
  True Diversification*. PanAgora Asset Management.
- Maillard, S., Roncalli, T., & Teiletche, J. (2010). *The Properties of
  Equally Weighted Risk Contribution Portfolios*. Journal of Portfolio
  Management, 36(4), 60-70.

## Develop and test

```bash
uv sync
uv run pytest
```

## Risk note

Educational implementation of a published allocation approach, not
investment advice. A backtest on historical data does not establish
future performance.
