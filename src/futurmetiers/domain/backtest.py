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
    known_year: int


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
    model: ProjectionModel,
    panel: EmploymentPanel,
    origin: int,
    horizon: int,
    data_lag: int = 0,
) -> BacktestResult:
    """Lance une projection « comme si on était en `origin` » et la note.

    `data_lag` : nombre d'années de retard de l'information. Avec des données lissées
    sur 3 ans centrées, la valeur d'une année contient l'année suivante : il faut
    `data_lag=1` pour que le modèle ne voie que ce qui était réellement connu.

    Seuls les métiers présents à l'origine ET à la cible sont notés ; les parts sont
    renormalisées sur ce périmètre commun pour que prévision et réalité soient comparables.
    Les métiers disparus (souvent un changement de nomenclature) sont listés, pas cachés.
    """
    if data_lag < 0:
        raise ValueError("le délai d'information ne peut pas être négatif")
    target = origin + horizon
    known = origin - data_lag
    if target not in panel.years():
        raise KeyError(f"année cible {target} absente du panel")
    history = panel.until(known)  # seule vue donnée au modèle : pas de futur
    forecasts = model.project(history, target)

    at_origin = panel.occupations_in(known)
    at_target = panel.occupations_in(target)
    scored = sorted(at_origin & at_target & set(forecasts))
    dropped = tuple(sorted(at_origin - at_target))

    base = _renormalise({o: panel.employment(o, known) for o in scored})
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
        known_year=known,
    )
