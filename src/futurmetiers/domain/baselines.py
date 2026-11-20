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


def _log_slopes(history: EmploymentPanel, lookback: int, name: str) -> dict[str, float]:
    """Pente annuelle moyenne du log de la part de chaque métier sur `lookback` années.

    Pente nulle (la part ne bouge pas) quand elle est incalculable : métier absent ou à
    part nulle au début de la fenêtre.
    """
    last = max(history.years())
    start = last - lookback
    if start not in history.years():
        raise InsufficientHistoryError(f"{name} a besoin de l'année {start} dans l'historique")
    now, before = history.shares(last), history.shares(start)
    slopes: dict[str, float] = {}
    for occ, share in now.items():
        past = before.get(occ, 0.0)
        slopes[occ] = math.log(share / past) / lookback if past > 0 and share > 0 else 0.0
    return slopes


def _project_with_slopes(
    history: EmploymentPanel, target_year: int, slopes: dict[str, float], steps: float
) -> dict[str, Forecast]:
    """Applique `steps` années « effectives » de pente à la part actuelle, puis renormalise."""
    last = max(history.years())
    raw = {
        occ: share * math.exp(slopes[occ] * steps) for occ, share in history.shares(last).items()
    }
    return {
        occ: Forecast(occ, target_year, min(share, 1.0)) for occ, share in _normalise(raw).items()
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
        _, horizon = _horizon(history, target_year)
        slopes = _log_slopes(history, self.lookback, self.name)
        return _project_with_slopes(history, target_year, slopes, horizon)


@dataclass(frozen=True)
class DampedTrendShareModel:
    """Tendance amortie (Gardner & McKenzie, 1985) : chaque année on ne garde qu'une
    fraction `phi` de la pente de l'année précédente. phi=0 : naïf ; phi=1 : tendance."""

    lookback: int = 5
    phi: float = 0.8

    def __post_init__(self) -> None:
        if not 0.0 <= self.phi <= 1.0:
            raise ValueError("phi doit être entre 0 et 1")

    @property
    def name(self) -> str:
        return f"damped{self.lookback}"

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        _, horizon = _horizon(history, target_year)
        slopes = _log_slopes(history, self.lookback, self.name)
        steps = sum(self.phi**i for i in range(1, horizon + 1))
        return _project_with_slopes(history, target_year, slopes, steps)


@dataclass(frozen=True)
class CombinationModel:
    """Moyenne géométrique à poids égaux des parts projetées par plusieurs modèles."""

    members: tuple[ProjectionModel, ...]

    def __post_init__(self) -> None:
        if not self.members:
            raise ValueError("une combinaison a besoin d'au moins un modèle")

    @property
    def name(self) -> str:
        return "combo(" + "+".join(m.name for m in self.members) + ")"

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        runs = [m.project(history, target_year) for m in self.members]
        common = set.intersection(*(set(r) for r in runs))
        raw: dict[str, float] = {}
        for occ in common:
            shares = [r[occ].share for r in runs]
            raw[occ] = (
                0.0 if min(shares) == 0 else math.exp(sum(map(math.log, shares)) / len(shares))
            )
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
