"""Modèles de référence : ce que tout modèle « intelligent » doit battre.

- NaiveShareModel : la part de chaque métier reste constante (référence du BLS).
- TrendShareModel : on prolonge la croissance de la part observée sur `lookback` années.
- EmpiricalBand : ajoute une fourchette à n'importe quel modèle, calibrée sur ses
  propres erreurs passées (pseudo-backtests DANS l'historique uniquement).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from futurmetiers.domain.errors import InsufficientHistoryError
from futurmetiers.domain.forecast import Forecast
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.ports import ProjectionModel


def _horizon(history: EmploymentPanel, target_year: int) -> tuple[int, int]:
    last = max(history.years())
    if target_year <= last:
        raise ValueError(f"l'année cible {target_year} doit être après {last}")
    return last, target_year - last


def _normalise(raw: dict[str, float]) -> dict[str, float]:
    total = sum(raw.values())
    if total == 0:
        return raw
    return {occ: value / total for occ, value in raw.items()}


@dataclass(frozen=True)
class NaiveShareModel:
    name: str = "naive"

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        last, _ = _horizon(history, target_year)
        return {
            occ: Forecast(occ, target_year, share) for occ, share in history.shares(last).items()
        }


@dataclass(frozen=True)
class TrendShareModel:
    """Prolonge le taux de croissance annuel moyen de la part de chaque métier.

    Un métier absent ou à part nulle au début de la fenêtre garde sa part actuelle
    (on ne peut pas calculer de taux de croissance depuis zéro).
    """

    lookback: int = 5

    @property
    def name(self) -> str:
        return f"trend{self.lookback}"

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        last, horizon = _horizon(history, target_year)
        start = last - self.lookback
        if start not in history.years():
            raise InsufficientHistoryError(
                f"{self.name} a besoin de l'année {start} dans l'historique"
            )
        now, before = history.shares(last), history.shares(start)
        raw: dict[str, float] = {}
        for occ, share in now.items():
            past = before.get(occ, 0.0)
            if past > 0 and share > 0:
                raw[occ] = share * (share / past) ** (horizon / self.lookback)
            else:
                raw[occ] = share
        return {
            occ: Forecast(occ, target_year, min(share, 1.0))
            for occ, share in _normalise(raw).items()
        }


def _quantile(sorted_values: list[float], q: float) -> float:
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = q * (len(sorted_values) - 1)
    low = math.floor(pos)
    high = min(low + 1, len(sorted_values) - 1)
    return sorted_values[low] + (sorted_values[high] - sorted_values[low]) * (pos - low)


@dataclass(frozen=True)
class EmpiricalBand:
    """Fourchette empirique : quantiles des erreurs log du modèle sur des origines passées."""

    inner: ProjectionModel
    coverage: float = 0.8

    def __post_init__(self) -> None:
        if not 0.0 < self.coverage < 1.0:
            raise ValueError("la couverture doit être strictement entre 0 et 1")

    @property
    def name(self) -> str:
        return f"{self.inner.name}+band{round(self.coverage * 100)}"

    def _past_log_errors(self, history: EmploymentPanel, horizon: int) -> list[float]:
        years = history.years()
        errors: list[float] = []
        for origin in years:
            target = origin + horizon
            if target not in years:
                continue
            try:
                past = self.inner.project(history.until(origin), target)
            except InsufficientHistoryError:
                continue
            actual = history.shares(target)
            for occ, forecast in past.items():
                real = actual.get(occ, 0.0)
                if forecast.share > 0 and real > 0:
                    errors.append(math.log(real / forecast.share))
        return sorted(errors)

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        _, horizon = _horizon(history, target_year)
        errors = self._past_log_errors(history, horizon)
        if not errors:
            raise InsufficientHistoryError(
                f"aucune fenêtre passée de {horizon} ans pour calibrer la fourchette"
            )
        q_low = _quantile(errors, (1 - self.coverage) / 2)
        q_high = _quantile(errors, (1 + self.coverage) / 2)
        banded: dict[str, Forecast] = {}
        for occ, f in self.inner.project(history, target_year).items():
            lower = min(f.share, f.share * math.exp(q_low))
            upper = min(1.0, max(f.share, f.share * math.exp(q_high)))
            banded[occ] = Forecast(occ, target_year, f.share, lower, upper)
        return banded
