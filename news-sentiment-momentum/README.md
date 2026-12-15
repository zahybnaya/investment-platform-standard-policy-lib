# News Sentiment Momentum

**Family:** Sentiment · **Tickers:** any single ticker · **Status:** Placeholder -- needs a news sentiment feed

## Method (intended)

Media sentiment has been shown to have short-horizon predictive power on
returns, both as a contrarian signal (overreaction to very negative news
reverts) and as a momentum signal (sentiment drift continues as news
diffuses slowly through the market). The intended policy would average a
daily per-ticker sentiment score over `sentiment_lookback_bars` and take
a position in the direction of sentiment once its magnitude clears
`sentiment_threshold`, treating persistent sentiment as information the
price has not yet fully incorporated.

## Data needed

A per-ticker **news/text sentiment score feed** -- a daily (or intraday)
aggregated sentiment score derived from news articles and/or filings,
plus an article-count field to gauge coverage volume. This is not OHLCV
market data, and this platform's `DataManager` registry does not
register sentiment feeds today. See `MANIFEST.json`'s
`info.required_data`.

## Status: Placeholder -- needs a news sentiment feed

The constructor raises `PlaceholderDataUnavailable` immediately, naming
the missing data, rather than running on a silent default or fallback.

## Parameters (declared, not yet runnable)

| Name | Type | Default | Description |
|---|---|---|---|
| `sentiment_lookback_bars` | `int` | `5` | Bars over which the sentiment score is averaged. |
| `sentiment_threshold` | `float` | `0.2` | Minimum absolute average sentiment score required to act. |

## Assumptions and limitations (once data is available)

- Sentiment scoring methodology (lexicon-based vs. a trained classifier,
  source weighting, de-duplication of syndicated articles) materially
  changes the signal; this policy is agnostic to it but depends entirely
  on it being reliable.
- Low-coverage tickers (few articles per day) would need either a
  minimum article-count gate or wider smoothing to avoid acting on noise
  from a single outlier headline.
- The momentum-vs-reversion effect documented in the literature is
  horizon-dependent; a single fixed `sentiment_lookback_bars` cannot
  capture both the short-horizon reversal and the longer drift effect
  simultaneously.

## References

- Tetlock, P. C. (2007). *Giving Content to Investor Sentiment: The Role
  of Media in the Stock Market*. Journal of Finance, 62(3), 1139-1168.
- Ke, Z. T., Kelly, B. T., & Xiu, D. (2019). *Predicting Returns with Text
  Data*. NBER Working Paper No. 26186.

## Develop and test

```bash
uv sync
uv run pytest
```

Tests confirm the policy refuses to construct or run, naming the missing
data, rather than that it produces any trading signal.
