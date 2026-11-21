"""Sous-familles de métiers (codes FAP à 5 caractères, ex. « L5X91 » dans « L5X »).

`ParentSplitModel` : on projette la famille, puis chaque sous-famille garde sa part dans la
famille à la dernière année connue (candidat B de docs/preregistration/2026-11-21-v5).
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from futurmetiers.domain.forecast import Forecast
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.ports import ProjectionModel

PARENT_LEN = 3


def parent(code: str) -> str:
    return code[:PARENT_LEN]


def children_of(codes: Iterable[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    for code in sorted(codes):
        out[parent(code)].append(code)
    return dict(out)


def aggregate(panel: EmploymentPanel) -> EmploymentPanel:
    by_year: dict[int, dict[str, float]] = {}
    for year in panel.years():
        row: dict[str, float] = defaultdict(float)
        for code in panel.occupations_in(year):
            row[parent(code)] += panel.employment(code, year)
        by_year[year] = dict(row)
    return EmploymentPanel(by_year)


@dataclass(frozen=True)
class ParentSplitModel:
    inner: ProjectionModel

    @property
    def name(self) -> str:
        return f"part-dans-famille({self.inner.name})"

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        last = max(history.years())
        families = self.inner.project(aggregate(history), target_year)
        out: dict[str, Forecast] = {}
        for fam, codes in children_of(history.occupations_in(last)).items():
            if fam not in families:
                continue
            f = families[fam]
            total = sum(history.employment(c, last) for c in codes)
            for code in codes:
                w = history.employment(code, last) / total if total else 0.0
                out[code] = Forecast(
                    code,
                    target_year,
                    f.share * w,
                    None if f.lower is None else f.lower * w,
                    None if f.upper is None else f.upper * w,
                )
        return out


@dataclass(frozen=True)
class BorrowedBand:
    """Centre d'un modèle, zone d'un autre (mêmes rapports bas/centre et haut/centre)."""

    center: ProjectionModel
    zone: ProjectionModel

    @property
    def name(self) -> str:
        return f"centre({self.center.name})+zone({self.zone.name})"

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        mids = self.center.project(history, target_year)
        zones = self.zone.project(history, target_year)
        out: dict[str, Forecast] = {}
        for code, m in mids.items():
            z = zones.get(code)
            if z is None or z.lower is None or z.upper is None or z.share == 0:
                out[code] = m
                continue
            out[code] = Forecast(
                code,
                target_year,
                m.share,
                min(m.share, m.share * z.lower / z.share),
                min(1.0, max(m.share, m.share * z.upper / z.share)),
            )
        return out
