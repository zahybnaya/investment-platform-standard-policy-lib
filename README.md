# investment-platform-standard-policy-lib

A standard library of importable policies for
[investment-platform](https://github.com/zahybnaya/investment-platform).
See [zahybnaya/investment-platform#99](https://github.com/zahybnaya/investment-platform/issues/99).

Each top-level directory is one self-contained **policy project**: its own
`MANIFEST.json` (Core manifest format v1), `pyproject.toml`, entry class,
README and tests. A project is imported into a platform checkout one at a
time with:

```bash
uv run --project <path-to-investment-platform> python -m platform_execution \
  import-policy <path-to-this-project>
```

This repository holds **no market data and no fallback defaults**. Every
policy declares what it needs in its manifest; the platform's `DataManager`
registry resolves it, and `check_data_requirements` refuses a policy up
front, by name, when a declared ticker or field isn't registered.

## Policy index

| Policy | Family | Tickers | Data needed | Status |
|---|---|---|---|---|
| [`trend-following`](trend-following) | Trend following | any 1 | OHLCV close | Runnable |
| [`time-series-momentum`](time-series-momentum) | Momentum | any 1 | OHLCV close | Runnable |
| [`dual-momentum`](dual-momentum) | Momentum | basket, 2+ | OHLCV close | Runnable |
| [`volatility-managed-trend`](volatility-managed-trend) | Trend following | any 1 | OHLCV close | Runnable |
| [`donchian-breakout`](donchian-breakout) | Trend following | any 1 | OHLCV high/low/close | Runnable |
| [`bollinger-mean-reversion`](bollinger-mean-reversion) | Mean reversion | any 1 | OHLCV close | Runnable |
| [`rsi2-mean-reversion`](rsi2-mean-reversion) | Mean reversion | any 1 | OHLCV close | Runnable |
| [`inverse-volatility-risk-parity`](inverse-volatility-risk-parity) | Risk parity | basket, 2+ | OHLCV close | Runnable |
| [`kama-trend`](kama-trend) | Trend following | any 1 | OHLCV close | Runnable |
| [`volatility-regime-trend-filter`](volatility-regime-trend-filter) | Trend following | any 1 | OHLCV close | Runnable |
| [`multi-horizon-trend-ensemble`](multi-horizon-trend-ensemble) | Momentum | any 1 | OHLCV close | Runnable |
| [`fundamentals-value-tilt`](fundamentals-value-tilt) | Value | basket, 2+ | Fundamentals (P/E, P/B, EV/EBITDA) | Placeholder -- needs fundamentals data |
| [`options-skew-signal`](options-skew-signal) | Options | any 1 | Options chain (put/call IV) | Placeholder -- needs options chain data |
| [`news-sentiment-momentum`](news-sentiment-momentum) | Sentiment | any 1 | News/text sentiment feed | Placeholder -- needs a sentiment feed |
| [`macro-regime-allocation`](macro-regime-allocation) | Macro | basket, 2+ | Macro series (yield curve, PMI, CPI) | Placeholder -- needs macro series |

All 10 OHLCV policies announced on #99 are in. The four placeholders
above exist to record data requirements this platform cannot yet
satisfy: each refuses to construct, naming the missing data (see each
one's README and tests), rather than running on a silent fallback. See
[`docs/platform-changes-needed.md`](docs/platform-changes-needed.md) for
what it would take for the platform itself to enforce that refusal
*before* import, the way `check_data_requirements` already does for
OHLCV.

## Develop and test

Every policy project is independently runnable:

```bash
cd <project>
uv sync
uv run pytest
```

The repo-level `tests/test_library.py` (run from the repo root with
`uv sync && uv run pytest`) discovers every project, validates its
manifest against Core's `investment_platform_core.manifest` contract,
and runs a short synthetic backtest of each runnable (non-placeholder)
policy.

## License

Not yet set -- see zahybnaya/investment-platform#99 for the open question
to the repo owner.
