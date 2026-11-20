"""Perspectives : la trajectoire projetée année par année, avec sa fourchette.

Contrairement au backtest, on utilise ici TOUT l'historique publié : il n'y a pas de
« futur caché », seulement le vrai futur.
"""

from __future__ import annotations

from dataclasses import dataclass

from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.ports import ProjectionModel


@dataclass(frozen=True, slots=True)
class OutlookPoint:
    year: int
    share: float
    lower: float
    upper: float


def project_outlook(
    model: ProjectionModel, history: EmploymentPanel, years: int
) -> dict[str, list[OutlookPoint]]:
    if years < 1:
        raise ValueError("il faut au moins une année de projection")
    last = max(history.years())
    outlook: dict[str, list[OutlookPoint]] = {}
    for year in range(last + 1, last + years + 1):
        for occ, f in model.project(history, year).items():
            lower = f.share if f.lower is None else f.lower
            upper = f.share if f.upper is None else f.upper
            outlook.setdefault(occ, []).append(OutlookPoint(year, f.share, lower, upper))
    return outlook
