"""Repo-level contract test: every policy project's manifest must validate,
and every *runnable* (non-placeholder) one must survive a short synthetic
backtest without raising.

A policy project is any top-level directory containing both
`MANIFEST.json` and `pyproject.toml`. A manifest whose `info.status` is
`"placeholder"` is validated but never backtested here -- it exists to
declare a data requirement the platform cannot yet satisfy (see each
placeholder's own README and tests for its refusal behavior).
"""

from __future__ import annotations

import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from investment_platform_core import ActionSpace, State, TickerSet, allowed_tickers, load_action_space, validate_actions
from investment_platform_core.manifest import PolicyManifest, TickerBasket, validate_policy_manifest

from synthetic import GrowingMarketView, SimplePortfolioView, synthetic_price_path

ROOT = Path(__file__).resolve().parent.parent


def discover_policy_projects() -> list[Path]:
    projects = []
    for entry in sorted(ROOT.iterdir()):
        if not entry.is_dir() or entry.name.startswith(".") or entry.name == "tests":
            continue
        if (entry / "MANIFEST.json").is_file() and (entry / "pyproject.toml").is_file():
            projects.append(entry)
    return projects


PROJECT_DIRS = discover_policy_projects()


def _load_manifest(project_dir: Path) -> PolicyManifest:
    return validate_policy_manifest(project_dir)


@pytest.mark.parametrize("project_dir", PROJECT_DIRS, ids=lambda p: p.name)
def test_manifest_is_valid(project_dir: Path) -> None:
    manifest = _load_manifest(project_dir)
    assert manifest.format_version == 1
    assert manifest.name


def test_library_declares_at_least_one_project() -> None:
    assert PROJECT_DIRS, "expected at least one policy project at the repo root"


def _import_policy_class(project_dir: Path, manifest: PolicyManifest):
    module_name = f"_policy_lib_{project_dir.name.replace('-', '_')}"
    policy_file = project_dir / manifest.entry.file
    spec = importlib.util.spec_from_file_location(module_name, policy_file)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        del sys.modules[module_name]
    return getattr(module, manifest.entry.policy_class)


def _tickers_for(manifest: PolicyManifest) -> TickerSet:
    count = manifest.tickers.per_instance
    count = count.min if isinstance(count, TickerBasket) else count
    if manifest.tickers.supported == "*":
        return allowed_tickers()[:count]
    return tuple(manifest.tickers.supported[:count])


def _build_kwargs(manifest: PolicyManifest, tickers: TickerSet) -> dict:
    kwargs = {parameter.name: parameter.default for parameter in manifest.parameters if parameter.has_default}
    missing = [p.name for p in manifest.parameters if not p.has_default]
    assert not missing, f"{manifest.name}: parameters without a default can't be auto-instantiated: {missing}"
    if manifest.tickers.constructor_arg is not None:
        per_instance = manifest.tickers.per_instance
        is_basket = isinstance(per_instance, TickerBasket) or (isinstance(per_instance, int) and per_instance != 1)
        kwargs[manifest.tickers.constructor_arg] = list(tickers) if is_basket else tickers[0]
    return kwargs


def runnable_projects() -> list[Path]:
    runnable = []
    for project_dir in PROJECT_DIRS:
        manifest = _load_manifest(project_dir)
        if manifest.info.get("status") != "placeholder":
            runnable.append(project_dir)
    return runnable


RUNNABLE_PROJECT_DIRS = runnable_projects()


@pytest.mark.parametrize("project_dir", RUNNABLE_PROJECT_DIRS, ids=lambda p: p.name)
def test_runnable_policy_survives_a_synthetic_backtest(project_dir: Path) -> None:
    manifest = _load_manifest(project_dir)
    tickers = _tickers_for(manifest)
    policy_class = _import_policy_class(project_dir, manifest)
    kwargs = _build_kwargs(manifest, tickers)
    policy = policy_class(**kwargs)

    action_space: ActionSpace = load_action_space(tickers)
    n_bars = min(max(manifest.data.warmup_bars + 80, 150), 500)
    paths = {ticker: synthetic_price_path(n_bars, seed=index) for index, ticker in enumerate(tickers)}

    start = datetime(2020, 1, 1, tzinfo=timezone.utc)
    market = GrowingMarketView(as_of=start)
    portfolio = SimplePortfolioView(cash=100_000.0)

    for i in range(n_bars):
        as_of = start + timedelta(days=i)
        market.as_of = as_of
        closes = {ticker: paths[ticker][i] for ticker in tickers}
        market.append(closes)
        portfolio.mark(closes)
        state = State(as_of=as_of, market=market, portfolio=portfolio, time_tick=i)
        actions = validate_actions(policy.decide(state, action_space), action_space)
        portfolio.apply(actions, closes)
