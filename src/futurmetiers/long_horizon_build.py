"""Backtest des horizons longs (voir docs/preregistration/2026-11-20-horizons-longs.md)."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from futurmetiers.domain.backtest import run_backtest
from futurmetiers.domain.baselines import DampedTrendShareModel, NaiveShareModel
from futurmetiers.domain.errors import InsufficientHistoryError
from futurmetiers.domain.long_horizon import HorizonRow, ScaledBand, horizon_verdict
from futurmetiers.domain.panel import EmploymentPanel

DATA_LAG = 1
HORIZONS = (5, 10, 15)
POWERS = {"principale": 0.5, "information": 1.0}


def _model(power: float) -> ScaledBand:
    return ScaledBand(
        DampedTrendShareModel(lookback=5, phi=0.8), base_horizon=5 + DATA_LAG, power=power
    )


def _width(model: ScaledBand, panel: EmploymentPanel, known: int, target: int) -> float:
    forecasts = model.project(panel.until(known), target)
    ratios = sorted(f.upper / f.lower for f in forecasts.values() if f.lower and f.upper)
    return ratios[len(ratios) // 2]


def evaluate(series: str, panel: EmploymentPanel, horizon: int, power: float) -> list[HorizonRow]:
    years = panel.years()
    model = _model(power)
    point = DampedTrendShareModel(lookback=5, phi=0.8)
    rows = []
    for origin in years:
        known, target = origin - DATA_LAG, origin + horizon
        if known not in years or target not in years:
            continue
        try:
            naive = run_backtest(NaiveShareModel(), panel, origin, horizon, data_lag=DATA_LAG)
        except InsufficientHistoryError:
            continue
        try:
            res = run_backtest(model, panel, origin, horizon, data_lag=DATA_LAG)
            coverage, width = res.coverage, _width(model, panel, known, target)
        except InsufficientHistoryError:
            try:
                res = run_backtest(point, panel, origin, horizon, data_lag=DATA_LAG)
            except InsufficientHistoryError:
                continue
            coverage, width = None, None
        rows.append(
            HorizonRow(series, origin, horizon, res.sum_abs_diff_pp, naive.sum_abs_diff_pp,
                       res.spearman, res.direction_accuracy, coverage, width)
        )  # fmt: skip
    return rows


def long_horizon_report(panels: dict[str, EmploymentPanel]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for h in HORIZONS:
        out[str(h)] = {}
        for law, p in POWERS.items():
            rows = [r for name, panel in panels.items() for r in evaluate(name, panel, h, p)]
            out[str(h)][law] = {"verdict": horizon_verdict(rows), "rows": [asdict(r) for r in rows]}
    return out
