import math

import pytest

from futurmetiers.domain.panel import EmploymentPanel, InvalidPanelError


def test_share_is_employment_over_total(stable_panel: EmploymentPanel) -> None:
    assert stable_panel.share("A", 2000) == pytest.approx(0.5)
    assert stable_panel.total(2000) == pytest.approx(100.0)


def test_until_drops_every_future_year(trending_panel: EmploymentPanel) -> None:
    history = trending_panel.until(2010)
    assert max(history.years()) == 2010
    with pytest.raises(KeyError):
        history.employment("A", 2011)


def test_until_requires_known_year(trending_panel: EmploymentPanel) -> None:
    with pytest.raises(KeyError):
        trending_panel.until(1990)


def test_occupations_present_in_a_year() -> None:
    panel = EmploymentPanel.from_records([("A", 2000, 1.0), ("B", 2001, 2.0)])
    assert panel.occupations_in(2000) == frozenset({"A"})


@pytest.mark.parametrize("bad", [-1.0, math.nan, math.inf])
def test_rejects_invalid_values(bad: float) -> None:
    with pytest.raises(InvalidPanelError):
        EmploymentPanel.from_records([("A", 2000, bad)])


def test_rejects_duplicates() -> None:
    with pytest.raises(InvalidPanelError):
        EmploymentPanel.from_records([("A", 2000, 1.0), ("A", 2000, 2.0)])


def test_rejects_empty() -> None:
    with pytest.raises(InvalidPanelError):
        EmploymentPanel.from_records([])
