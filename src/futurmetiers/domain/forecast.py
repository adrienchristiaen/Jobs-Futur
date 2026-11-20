"""Une projection : la part d'un métier dans l'emploi à une date, avec fourchette optionnelle.

On projette des PARTS (et non des effectifs) : c'est la convention du BLS pour évaluer
ses propres projections, et cela sépare l'effet métier de l'erreur sur l'emploi total.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Forecast:
    occupation: str
    target_year: int
    share: float
    lower: float | None = None
    upper: float | None = None

    def __post_init__(self) -> None:
        if not 0.0 <= self.share <= 1.0:
            raise ValueError(f"part hors de [0, 1] : {self.share}")
        if (self.lower is None) != (self.upper is None):
            raise ValueError("les bornes basse et haute vont ensemble")
        if (
            self.lower is not None
            and self.upper is not None
            and not 0.0 <= self.lower <= self.share <= self.upper <= 1.0
        ):
            raise ValueError(
                f"fourchette incohérente : {self.lower} <= {self.share} <= {self.upper}"
            )

    @property
    def has_interval(self) -> bool:
        return self.lower is not None

    def contains(self, value: float) -> bool:
        if self.lower is None or self.upper is None:
            raise ValueError("projection sans fourchette")
        return self.lower <= value <= self.upper
