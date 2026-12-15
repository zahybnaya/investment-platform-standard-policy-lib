# Options Skew Signal

**Family:** Options · **Tickers:** any single ticker · **Status:** Placeholder -- needs options chain data

## Method (intended)

The options "volatility smirk"/skew -- the spread between at-the-money put
and call implied volatility for the same expiry -- has been shown to
predict the underlying's future returns: a steepening put-heavy skew
(elevated put IV relative to call IV) tends to precede underperformance,
consistent with informed traders expressing bearish views in the options
market before it shows up in the stock price. The intended policy would
go short (or reduce long exposure) when the skew steepens beyond a
smoothed baseline, and hold a full long position when the skew is flat or
call-favoring.

## Data needed

Daily **options chain** data per ticker: at-the-money put and call
implied volatility for the nearest liquid expiry (plus strike/expiry
metadata to identify "at-the-money"). This is not OHLCV market data, and
this platform's `DataManager` registry does not register options chains
today. See `MANIFEST.json`'s `info.required_data`.

## Status: Placeholder -- needs options chain data

The constructor raises `PlaceholderDataUnavailable` immediately, naming
the missing data, rather than running on a silent default or fallback.

## Parameters (declared, not yet runnable)

| Name | Type | Default | Description |
|---|---|---|---|
| `skew_lookback_bars` | `int` | `20` | Bars over which the IV skew signal is smoothed. |

## Assumptions and limitations (once data is available)

- Options liquidity varies enormously by underlying; the signal is
  reliable mainly on liquid, actively-traded names with deep chains, and
  noisy or unusable on thin ones.
- A short position (or its budget-sizing equivalent on this platform,
  which supports long positions via buy/sell, not short selling) would
  need separate design work: this policy's "reduce exposure" intent is
  not the same as taking a short, which this platform's action contract
  does not currently express.
- The published skew-return relationship was documented primarily on
  US equity options; applicability to other underlyings is not
  guaranteed.

## References

- Xing, Y., Zhang, X., & Zhao, R. (2010). *What Does the Individual
  Option Volatility Smirk Tell Us About Future Equity Returns?* Journal
  of Financial and Quantitative Analysis, 45(3), 641-662.
- Bali, T. G., & Hovakimian, A. (2009). *Volatility Spreads and Expected
  Stock Returns*. Management Science, 55(11), 1797-1812.

## Develop and test

```bash
uv sync
uv run pytest
```

Tests confirm the policy refuses to construct or run, naming the missing
data, rather than that it produces any trading signal.
