# Platform/Core changes needed: enforcing non-OHLCV data requirements

This library's four placeholder policies (`fundamentals-value-tilt`,
`options-skew-signal`, `news-sentiment-momentum`, `macro-regime-allocation`)
each need a data kind the platform does not host today: fundamentals,
options chains, news sentiment, and macro series, respectively. Right
now each one's `__init__` raises immediately, naming what it needs -- a
defensive, policy-level refusal. But per the original ask on
[zahybnaya/investment-platform#99](https://github.com/zahybnaya/investment-platform/issues/99)
("the platform must refuse it up front with an error that names the
missing data"), the real enforcement belongs on the platform, the same
way `check_data_requirements` already refuses an OHLCV policy whose
ticker/field/history isn't registered -- **before** import, not only when
the policy happens to be constructed.

This repo should not (and does not) edit the platform or Core directly;
this document is the spec for whoever does. Two repos are affected:

## 1. Core (`investment_platform_core.manifest`): a declarable, generic data requirement

Today `MANIFEST.json`'s `data` block is OHLCV-only: `bar_size` is one of
the platform's served bar sizes, and `fields` is a subset of
`open/high/low/close/volume` (`DATA_FIELD_NAMES` in `manifest.py`).
There is no way to declare "this policy also needs fundamentals data"
within the schema at all -- not even informally, since an unknown
top-level or nested key is always a validation error by design.

Proposed addition, a new **optional top-level key**, `extra_data`, a
list of:

```json
{
  "extra_data": [
    {
      "kind": "fundamentals",
      "fields": ["trailing_pe", "price_to_book", "ev_to_ebitda"],
      "frequency": "quarterly",
      "description": "free text, for the platform's error message and the UI"
    }
  ]
}
```

- `kind`: a short slug. Whether this is a free string or a closed enum
  (`fundamentals` | `options_chain` | `news_sentiment` | `macro_series` |
  ...) is a platform design choice; a closed enum is safer (typo-proof)
  but means Core would need to version the enum as new kinds are added.
  An open string with the platform maintaining its own registry of
  recognized kinds (see below) is more flexible and matches how `data`
  already separates Core's schema from the platform's own dataset
  registry.
- `fields`: free list of strings (Core doesn't validate their names,
  same spirit as `data.fields` validating against a closed list --
  except here there is no universal closed list across data kinds, so
  the platform-side registry would own that).
- `frequency`, `description`: free text, informational, like `info`
  today.

This is additive and backward-compatible: an existing manifest with no
`extra_data` is unaffected (defaults to `()`), and `validate_manifest`
would need one new parse function (`_parse_extra_data_spec`, mirroring
`_parse_data_spec`) plus adding `extra_data` to `_TOP_LEVEL_KEYS` and to
`PolicyManifest`.

This repo currently puts the same information in each placeholder's
`MANIFEST.json` under `info.required_data` (a single object, not a list,
since each placeholder only needs one extra kind) -- `info` is free-form
and uninterpreted by Core today, so it's a safe place to park this until
`extra_data` exists, but it's not enforced by anything. Once `extra_data`
ships in Core, each placeholder's `MANIFEST.json` should move
`info.required_data` to `extra_data` (a one-line move per manifest, no
policy.py change needed -- the refusal logic in each `__init__` doesn't
read the manifest; it already raises unconditionally).

## 2. Platform (`investment-platform`): a registry for non-OHLCV data kinds, and a pre-import/pre-run check

Mirroring `platform_data.check_data_requirements`, the platform needs:

- A registry of what non-OHLCV data kinds it has sources for (today:
  none). Even an empty registry is useful -- it's what makes every
  `extra_data` declaration fail closed instead of being silently
  ignored.
- A check, run alongside `check_data_requirements` in both
  `import_policy` (`platform_execution`) and
  `validate_configuration`/`run_pipeline` (`platform_pipeline`), that
  walks a manifest's `extra_data` and raises/reports a `DataProblem`-like
  error for each `kind` with no registered source, naming the `kind` and
  its `fields` -- e.g.:

  ```
  Instance 'FundamentalsValueTilt-basket': market data is not ready:
    fundamentals: not registered (fields: trailing_pe, price_to_book, ev_to_ebitda)
  ```

  This should block import/run the same way a missing OHLCV ticker does
  today -- "refuses up front", per the original ask -- not just surface a
  warning.
- `python -m platform_pipeline --list-policies` should probably also
  report `extra_data` kinds with no registered source, the way it
  reports `missing_data_tickers` today, so the UI can say "needs
  fundamentals data" before a human even tries to import it.

None of this needs to land before this library's PRs merge -- the four
placeholders already refuse at construction time, which is a correct (if
less ideal) stopgap. This document exists so the platform/Core owner has
a concrete, scoped spec to implement the front-door version whenever
it's prioritized.
