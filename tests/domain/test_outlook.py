from itertools import pairwise

import pytest

from futurmetiers.domain.baselines import DampedTrendShareModel, EmpiricalBand, NaiveShareModel
from futurmetiers.domain.outlook import project_outlook
from futurmetiers.domain.panel import EmploymentPanel


def test_outlook_covers_each_future_year(trending_panel: EmploymentPanel) -> None:
    outlook = project_outlook(EmpiricalBand(DampedTrendShareModel(5, 0.8)), trending_panel, 3)
    assert [p.year for p in outlook["A"]] == [2021, 2022, 2023]


def test_outlook_points_have_consistent_bands(trending_panel: EmploymentPanel) -> None:
    outlook = project_outlook(EmpiricalBand(DampedTrendShareModel(5, 0.8)), trending_panel, 4)
    for points in outlook.values():
        for p in points:
            assert p.lower <= p.share <= p.upper


def test_model_without_band_gives_flat_band(trending_panel: EmploymentPanel) -> None:
    outlook = project_outlook(NaiveShareModel(), trending_panel, 2)
    p = outlook["A"][0]
    assert p.lower == p.share == p.upper


def test_growing_family_keeps_growing_but_slower(trending_panel: EmploymentPanel) -> None:
    outlook = project_outlook(DampedTrendShareModel(5, 0.8), trending_panel, 5)
    shares = [p.share for p in outlook["A"]]
    gains = [b - a for a, b in pairwise(shares)]
    assert all(g > 0 for g in gains)
    assert gains[-1] < gains[0]


def test_years_must_be_positive(trending_panel: EmploymentPanel) -> None:
    with pytest.raises(ValueError):
        project_outlook(NaiveShareModel(), trending_panel, 0)
