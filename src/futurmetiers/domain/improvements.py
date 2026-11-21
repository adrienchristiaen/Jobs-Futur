"""Améliorations candidates (pré-enregistrées le 2026-11-21, voir docs/preregistration).

1. FamilyBand : zone probable propre à chaque métier, selon son instabilité passée, jamais
   plus étroite que la zone commune pour les métiers financés par l'argent public.
2. ShrunkDampedModel : tendance amortie dont la pente des métiers aux chiffres bruités est
   rapprochée de celle de leur domaine (empirical Bayes).
3. Combinaison à trois : voir combo3() dans long_horizon_build.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field
from itertools import pairwise
from statistics import mean, median, pvariance

from futurmetiers.domain.baselines import (
    DampedTrendShareModel,
    EmpiricalBand,
    _horizon,
    _log_slopes,
    _project_with_slopes,
    _quantile,
)
from futurmetiers.domain.errors import InsufficientHistoryError
from futurmetiers.domain.forecast import Forecast
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.ports import ProjectionModel

PUBLIC_PREFIXES = ("P", "V", "W")
PUBLIC_CODES = {"T2A", "T2B", "T2Z"}
SCALE_LIMITS = (0.5, 2.5)


def is_public(code: str) -> bool:
    """Métiers surtout financés par l'argent public : administrations, armée, police, justice
    (P), santé et action sociale (V), enseignement et formation (W), aide à domicile et petite
    enfance (T2)."""
    return code.startswith(PUBLIC_PREFIXES) or code in PUBLIC_CODES


def _yearly_log_changes(history: EmploymentPanel, last: int, span: int) -> dict[str, list[float]]:
    years = [y for y in history.years() if last - span <= y <= last]
    out: dict[str, list[float]] = defaultdict(list)
    for a, b in pairwise(years):
        sa, sb = history.shares(a), history.shares(b)
        for occ, v in sb.items():
            if sa.get(occ, 0) > 0 and v > 0:
                out[occ].append(math.log(v / sa[occ]))
    return out


def volatility(history: EmploymentPanel, last: int, span: int = 10) -> dict[str, float]:
    """Écart-type des variations annuelles du log de la part, sur `span` ans."""
    return {
        occ: math.sqrt(pvariance(c)) if len(c) > 1 else 0.0
        for occ, c in _yearly_log_changes(history, last, span).items()
    }


def shrink_slopes(slopes: Mapping[str, float], noise: Mapping[str, float]) -> dict[str, float]:
    """Rapproche chaque pente de la moyenne de son domaine (première lettre du code), d'autant
    plus que son bruit est grand devant la dispersion réelle des pentes du domaine."""
    domains: dict[str, list[str]] = defaultdict(list)
    for occ in slopes:
        domains[occ[0]].append(occ)
    out: dict[str, float] = {}
    for members in domains.values():
        if len(members) < 2:
            out |= {m: slopes[m] for m in members}
            continue
        spread = pvariance([slopes[m] for m in members])
        # dispersion « vraie » des pentes : estimée par les moments, jamais sous la moitié de
        # la dispersion observée (évite d'écraser tout un domaine sur un seul métier bruité)
        tau2 = max(spread - mean(noise[m] for m in members), spread / 2, 1e-10)
        weights = {m: 1 / (tau2 + noise[m]) for m in members}
        center = sum(weights[m] * slopes[m] for m in members) / sum(weights.values())
        for m in members:
            w = tau2 / (tau2 + noise[m])
            out[m] = w * slopes[m] + (1 - w) * center
    return out


@dataclass(frozen=True)
class ShrunkDampedModel:
    lookback: int = 5
    phi: float = 0.8

    @property
    def name(self) -> str:
        return f"shrunk{self.lookback}"

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        _, horizon = _horizon(history, target_year)
        last = history.years()[-1]
        slopes = _log_slopes(history, self.lookback, self.name)
        changes = _yearly_log_changes(history, last, self.lookback)
        noise = {
            o: (pvariance(changes[o]) / self.lookback if len(changes.get(o, [])) > 1 else 0.0)
            for o in slopes
        }
        steps = sum(self.phi**i for i in range(1, horizon + 1))
        return _project_with_slopes(history, target_year, shrink_slopes(slopes, noise), steps)


@dataclass(frozen=True)
class FamilyBand:
    """Erreurs passées à `base_horizon` ans, mises en commun, élargies en racine carrée de
    l'horizon, puis multipliées par l'instabilité relative de chaque métier."""

    inner: ProjectionModel = field(default_factory=DampedTrendShareModel)
    base_horizon: int = 6
    coverage: float = 0.8
    scale_by_family: bool = True
    public_floor: bool = True
    calibrate_with: ProjectionModel | None = None  # modèle dont les erreurs passées font la zone

    @property
    def name(self) -> str:
        return f"{self.inner.name}+famband"

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        last = history.years()[-1]
        errors = EmpiricalBand(self.calibrate_with or self.inner, self.coverage)._past_log_errors(
            history, self.base_horizon
        )
        if not errors:
            raise InsufficientHistoryError("aucune fenêtre passée pour calibrer")
        k = math.sqrt((target_year - last) / self.base_horizon)
        q_low = _quantile(errors, (1 - self.coverage) / 2) * k
        q_high = _quantile(errors, (1 + self.coverage) / 2) * k
        vol = volatility(history, last)
        ref = median(v for v in vol.values() if v > 0) if any(vol.values()) else 1.0
        out = {}
        for occ, f in self.inner.project(history, target_year).items():
            s = 1.0
            if self.scale_by_family:
                s = min(max(vol.get(occ, ref) / ref, SCALE_LIMITS[0]), SCALE_LIMITS[1])
                if self.public_floor and is_public(occ):
                    s = max(s, 1.0)
            lower = min(f.share, f.share * math.exp(q_low * s))
            upper = min(1.0, max(f.share, f.share * math.exp(q_high * s)))
            out[occ] = Forecast(occ, target_year, f.share, lower, upper)
        return out


def interval_score(
    forecasts: Mapping[str, Forecast], actual: Mapping[str, float], alpha: float = 0.2
) -> float:
    """Score d'intervalle (Gneiting et Raftery, 2007) sur le log des parts, moyenne des métiers.
    Récompense une zone étroite, pénalise fortement quand la vraie valeur en sort."""
    scores = []
    for occ, f in forecasts.items():
        y = actual.get(occ)
        if not y or not f.lower or not f.upper:
            continue
        lo, hi, v = math.log(f.lower), math.log(f.upper), math.log(y)
        s = hi - lo
        if v < lo:
            s += 2 / alpha * (lo - v)
        if v > hi:
            s += 2 / alpha * (v - hi)
        scores.append(s)
    return mean(scores)
