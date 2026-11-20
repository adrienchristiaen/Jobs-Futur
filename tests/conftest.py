"""Jeux de données synthétiques pour les tests.

Ces chiffres sont INVENTÉS : ils servent uniquement à vérifier la mécanique du moteur,
jamais à tirer une conclusion sur un vrai métier.
"""

import pytest

from futurmetiers.domain.panel import EmploymentPanel


def _panel(rows: dict[str, dict[int, float]]) -> EmploymentPanel:
    return EmploymentPanel.from_records(
        (occ, year, value) for occ, series in rows.items() for year, value in series.items()
    )


@pytest.fixture
def stable_panel() -> EmploymentPanel:
    """Trois métiers dont la part dans l'emploi ne bouge jamais."""
    years = range(2000, 2021)
    return _panel(
        {
            "A": {y: 50.0 for y in years},
            "B": {y: 30.0 for y in years},
            "C": {y: 20.0 for y in years},
        }
    )


@pytest.fixture
def trending_panel() -> EmploymentPanel:
    """A croît de 5 %/an, B décline de 3 %/an, C est stable : tendances régulières."""
    years = range(2000, 2021)
    return _panel(
        {
            "A": {y: 100.0 * 1.05 ** (y - 2000) for y in years},
            "B": {y: 100.0 * 0.97 ** (y - 2000) for y in years},
            "C": {y: 100.0 for y in years},
        }
    )
