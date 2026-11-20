"""Panel d'emploi : effectifs par métier et par année.

Objet immuable. `until(year)` est la seule porte d'entrée vers un historique :
elle supprime physiquement toutes les années postérieures, ce qui rend la triche
temporelle (look-ahead) impossible côté modèle.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from types import MappingProxyType

from futurmetiers.domain.errors import InvalidPanelError

__all__ = ["EmploymentPanel", "InvalidPanelError"]

Record = tuple[str, int, float]


class EmploymentPanel:
    __slots__ = ("_by_year",)

    def __init__(self, by_year: Mapping[int, Mapping[str, float]]) -> None:
        if not by_year:
            raise InvalidPanelError("panel vide")
        self._by_year: Mapping[int, Mapping[str, float]] = MappingProxyType(
            {year: MappingProxyType(dict(row)) for year, row in sorted(by_year.items())}
        )

    @classmethod
    def from_records(cls, records: Iterable[Record]) -> EmploymentPanel:
        by_year: dict[int, dict[str, float]] = {}
        for occupation, year, value in records:
            if not math.isfinite(value) or value < 0:
                raise InvalidPanelError(f"valeur invalide pour {occupation} en {year} : {value}")
            row = by_year.setdefault(year, {})
            if occupation in row:
                raise InvalidPanelError(f"doublon pour {occupation} en {year}")
            row[occupation] = float(value)
        return cls(by_year)

    def years(self) -> list[int]:
        return list(self._by_year)

    def occupations_in(self, year: int) -> frozenset[str]:
        return frozenset(self._by_year[year])

    def employment(self, occupation: str, year: int) -> float:
        return self._by_year[year][occupation]

    def total(self, year: int) -> float:
        return sum(self._by_year[year].values())

    def share(self, occupation: str, year: int) -> float:
        total = self.total(year)
        if total == 0:
            raise InvalidPanelError(f"emploi total nul en {year}")
        return self.employment(occupation, year) / total

    def shares(self, year: int) -> dict[str, float]:
        return {occ: self.share(occ, year) for occ in self._by_year[year]}

    def until(self, year: int) -> EmploymentPanel:
        if year not in self._by_year:
            raise KeyError(f"année {year} absente du panel")
        return EmploymentPanel({y: row for y, row in self._by_year.items() if y <= year})

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, EmploymentPanel):
            return NotImplemented
        return dict(self._by_year) == dict(other._by_year)

    def __hash__(self) -> int:
        return hash(tuple((y, tuple(sorted(r.items()))) for y, r in self._by_year.items()))
