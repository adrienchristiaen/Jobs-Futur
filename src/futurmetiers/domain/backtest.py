"""Backtest : projeter depuis une origine passée et comparer à ce qui s'est vraiment passé."""

from __future__ import annotations

from dataclasses import dataclass

from futurmetiers.domain.forecast import Forecast
from futurmetiers.domain.metrics import (
    direction_accuracy,
    interval_coverage,
    spearman,
    sum_abs_share_diff_pp,
)
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.ports import ProjectionModel


@dataclass(frozen=True, slots=True)
class BacktestResult:
    model_name: str
    origin: int
    target_year: int
    n_occupations: int
    sum_abs_diff_pp: float
    direction_accuracy: float
    spearman: float | None
    coverage: float | None
    dropped_occupations: tuple[str, ...]


def _renormalise(values: dict[str, float]) -> dict[str, float]:
    total = sum(values.values())
    return {k: v / total for k, v in values.items()} if total else values


def _rescale(forecast: Forecast, new_share: float) -> Forecast:
    """Ramène une projection (et sa fourchette, proportionnellement) sur une nouvelle part."""
    if forecast.lower is None or forecast.upper is None:
        return Forecast(forecast.occupation, forecast.target_year, new_share)
    ratio = new_share / forecast.share if forecast.share else 1.0
    return Forecast(
        forecast.occupation,
        forecast.target_year,
        new_share,
        min(new_share, forecast.lower * ratio),
        min(1.0, max(new_share, forecast.upper * ratio)),
    )


def run_backtest(
    model: ProjectionModel, panel: EmploymentPanel, origin: int, horizon: int
) -> BacktestResult:
    """Lance une projection « comme si on était en `origin` » et la note.

    Seuls les métiers présents à l'origine ET à la cible sont notés ; les parts sont
    renormalisées sur ce périmètre commun pour que prévision et réalité soient comparables.
    Les métiers disparus (souvent un changement de nomenclature) sont listés, pas cachés.
    """
    target = origin + horizon
    if target not in panel.years():
        raise KeyError(f"année cible {target} absente du panel")
    history = panel.until(origin)  # seule vue donnée au modèle : pas de futur
    forecasts = model.project(history, target)

    at_origin = panel.occupations_in(origin)
    at_target = panel.occupations_in(target)
    scored = sorted(at_origin & at_target & set(forecasts))
    dropped = tuple(sorted(at_origin - at_target))

    base = _renormalise({o: panel.employment(o, origin) for o in scored})
    actual = _renormalise({o: panel.employment(o, target) for o in scored})
    pred_shares = _renormalise({o: forecasts[o].share for o in scored})
    rescaled = {o: _rescale(forecasts[o], pred_shares[o]) for o in scored}

    growth_keys = [o for o in scored if base[o] > 0]
    rho = (
        spearman(
            [rescaled[o].share / base[o] for o in growth_keys],
            [actual[o] / base[o] for o in growth_keys],
        )
        if len(growth_keys) >= 2
        else None
    )

    return BacktestResult(
        model_name=model.name,
        origin=origin,
        target_year=target,
        n_occupations=len(scored),
        sum_abs_diff_pp=sum_abs_share_diff_pp(rescaled, actual),
        direction_accuracy=direction_accuracy(rescaled, base, actual),
        spearman=rho,
        coverage=interval_coverage(rescaled, actual),
        dropped_occupations=dropped,
    )
