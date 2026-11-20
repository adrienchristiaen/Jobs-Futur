"""Horizons longs (10 ans et plus) : fourchette extrapolée et règle d'affichage pré-enregistrée.

Au-delà de 5 ans, l'historique ne contient pas assez de fenêtres de même longueur pour
calibrer une fourchette sur les erreurs passées. On part donc des erreurs à 5 ans, qu'on
élargit selon une loi fixée à l'avance : racine carrée (erreurs qui se compensent en partie)
ou linéaire (erreurs qui s'accumulent). Le backtest dit laquelle tient, s'il y en a une.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import mean
from typing import Any

from futurmetiers.domain.baselines import EmpiricalBand, _quantile
from futurmetiers.domain.errors import InsufficientHistoryError
from futurmetiers.domain.forecast import Forecast
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.ports import ProjectionModel

# Règle d'affichage (pré-enregistrée le 2026-11-20)
MIN_WIN_SHARE = 2 / 3
COVERAGE_RANGE = (0.70, 0.90)
MAX_WIDTH_RATIO = 2.0  # haut de fourchette / bas de fourchette, médiane des métiers


@dataclass(frozen=True)
class ScaledBand:
    inner: ProjectionModel
    base_horizon: int = 5
    power: float = 0.5
    coverage: float = 0.8

    @property
    def name(self) -> str:
        return f"{self.inner.name}+scaled{self.power:g}"

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        last = history.years()[-1]
        horizon = target_year - last
        errors = EmpiricalBand(self.inner, self.coverage)._past_log_errors(
            history, self.base_horizon
        )
        if not errors:
            raise InsufficientHistoryError("aucune fenêtre de 5 ans pour calibrer")
        k = (horizon / self.base_horizon) ** self.power
        q_low = _quantile(errors, (1 - self.coverage) / 2) * k
        q_high = _quantile(errors, (1 + self.coverage) / 2) * k
        out = {}
        for occ, f in self.inner.project(history, target_year).items():
            lower = min(f.share, f.share * math.exp(q_low))
            upper = min(1.0, max(f.share, f.share * math.exp(q_high)))
            out[occ] = Forecast(occ, target_year, f.share, lower, upper)
        return out


@dataclass(frozen=True)
class HorizonRow:
    series: str
    origin: int
    horizon: int
    model_error: float
    naive_error: float
    rank: float | None
    direction: float
    coverage: float | None
    width_ratio: float | None


def horizon_verdict(rows: list[HorizonRow]) -> dict[str, Any]:
    reasons = []
    wins = sum(r.model_error < r.naive_error for r in rows)
    if wins < MIN_WIN_SHARE * len(rows):
        reasons.append(f"ne bat le naïf que {wins} fois sur {len(rows)}")
    ranks = [r.rank for r in rows if r.rank is not None]
    if not ranks or mean(ranks) <= 0:
        reasons.append("classement des métiers pas meilleur que le hasard (rang ≤ 0)")
    covs = [r.coverage for r in rows if r.coverage is not None]
    cov = mean(covs) if covs else None
    if cov is None or not COVERAGE_RANGE[0] <= cov <= COVERAGE_RANGE[1]:
        reasons.append("couverture de la fourchette hors de 70–90 %")
    widths = sorted(r.width_ratio for r in rows if r.width_ratio is not None)
    width = widths[len(widths) // 2] if widths else None
    if width is not None and width > MAX_WIDTH_RATIO:
        reasons.append(f"fourchette trop large (haut = {width:.1f} × bas)")
    return {
        "show_number": not reasons,
        "reasons": reasons,
        "wins": wins,
        "runs": len(rows),
        "mean_rank": mean(ranks) if ranks else None,
        "coverage": cov,
        "width_ratio": width,
        "model_error": mean(r.model_error for r in rows) if rows else None,
        "naive_error": mean(r.naive_error for r in rows) if rows else None,
    }


@dataclass(frozen=True)
class HorizonSwitch:
    """Fourchette calibrée directement jusqu'à `max_short` ans, extrapolée au-delà."""

    short: ProjectionModel
    long: ProjectionModel
    max_short: int = 6

    @property
    def name(self) -> str:
        return f"{self.short.name}|{self.long.name}"

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        horizon = target_year - history.years()[-1]
        chosen = self.short if horizon <= self.max_short else self.long
        return chosen.project(history, target_year)
