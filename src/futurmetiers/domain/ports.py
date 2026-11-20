"""Ports (interfaces) du domaine. Les modèles et les sources de données s'y branchent."""

from __future__ import annotations

from typing import Protocol

from futurmetiers.domain.forecast import Forecast
from futurmetiers.domain.panel import EmploymentPanel


class ProjectionModel(Protocol):
    """Un modèle ne reçoit QUE l'historique jusqu'à la date d'origine."""

    @property
    def name(self) -> str: ...

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]: ...


class EmploymentSource(Protocol):
    def load(self) -> EmploymentPanel: ...
