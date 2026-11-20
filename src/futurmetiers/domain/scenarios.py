"""Scénarios « et si… » : crises, budgets publics, IA.

Ce ne sont PAS des prévisions. Chaque scénario applique une hypothèse explicite et sourcée
à la trajectoire centrale, pour montrer ce qui changerait si elle se réalisait.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence

from futurmetiers.domain.panel import EmploymentPanel

PHI = 0.8  # même amortissement que le modèle publié
LOOKBACK = 5


def _damped_level(panel: EmploymentPanel, occ: str, known: int, horizon: int) -> float | None:
    start = known - LOOKBACK
    try:
        now, past = panel.employment(occ, known), panel.employment(occ, start)
    except KeyError:
        return None
    if now <= 0 or past <= 0:
        return None
    slope = math.log(now / past) / LOOKBACK
    return now * math.exp(slope * sum(PHI**i for i in range(1, horizon + 1)))


def crisis_deviation(panel: EmploymentPanel, known_year: int, horizon: int) -> dict[str, float]:
    """Écart relatif, `horizon` ans après `known_year`, entre l'emploi réel et sa tendance amortie
    d'avant la crise (en effectifs, donc y compris la baisse de l'emploi total)."""
    target = known_year + horizon
    out: dict[str, float] = {}
    for occ in panel.occupations_in(known_year) & panel.occupations_in(target):
        trend = _damped_level(panel, occ, known_year, horizon)
        if trend:
            out[occ] = panel.employment(occ, target) / trend - 1
    return out


def normal_deviation_band(
    panel: EmploymentPanel, horizon: int, exclude: Iterable[int], q: float = 0.1
) -> dict[str, tuple[float, float]]:
    """Écarts « ordinaires » (hors crise) de chaque métier : quantiles q et 1-q.
    Un écart de crise qui reste dans cette bande ne se distingue pas du bruit habituel."""
    banned = set(exclude)
    samples: dict[str, list[float]] = {}
    for known in panel.years():
        window = set(range(known - LOOKBACK, known + horizon + 1))  # tendance comprise
        if window & banned or known + horizon not in panel.years():
            continue
        for occ, d in crisis_deviation(panel, known, horizon).items():
            samples.setdefault(occ, []).append(d)
    bands = {}
    for occ, values in samples.items():
        values.sort()
        lo = values[int(q * (len(values) - 1))]
        hi = values[round((1 - q) * (len(values) - 1))]
        bands[occ] = (lo, hi)
    return bands


def ai_adjustment(
    exposure: Mapping[str, float], weights: Mapping[str, float], beta: float, years: int
) -> dict[str, float]:
    """Multiplicateur d'emploi après `years` ans : les métiers plus exposés que la moyenne
    (pondérée par l'emploi) croissent de `beta` par an et par point d'exposition en moins,
    les moins exposés d'autant en plus. Effet de réallocation, nul en moyenne (log)."""
    total = sum(weights[o] for o in exposure)
    mean = sum(exposure[o] * weights[o] for o in exposure) / total
    return {o: math.exp(-beta * (e - mean) * years) for o, e in exposure.items()}


def budget_path(
    baseline: Sequence[tuple[int, float]],
    now: float,
    public_share: float,
    annual_rate: float,
    start: int,
) -> list[tuple[int, float]]:
    """La part financée publiquement suit `annual_rate` depuis son niveau actuel ;
    le reste suit la trajectoire centrale."""
    return [
        (y, (1 - public_share) * v + public_share * now * (1 + annual_rate) ** (y - start))
        for y, v in baseline
    ]
