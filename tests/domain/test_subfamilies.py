import pytest

from futurmetiers.domain.forecast import Forecast
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.subfamilies import ParentSplitModel, aggregate, children_of


class FixedModel:
    """Projette une part et une zone fixes pour chaque famille."""

    name = "fixe"

    def __init__(self, values: dict[str, tuple[float, float, float]]) -> None:
        self.values = values

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        assert set(history.occupations_in(max(history.years()))) == set(self.values)
        return {o: Forecast(o, target_year, s, lo, up) for o, (s, lo, up) in self.values.items()}


def panel() -> EmploymentPanel:
    return EmploymentPanel(
        {
            2020: {"A0X01": 10, "A0X02": 30, "B1X01": 60},
            2021: {"A0X01": 20, "A0X02": 20, "B1X01": 60},
        }
    )


def test_aggregate_sums_children_by_parent() -> None:
    agg = aggregate(panel())
    assert agg.employment("A0X", 2021) == 40
    assert agg.employment("B1X", 2020) == 60


def test_children_of_groups_codes() -> None:
    assert children_of(["A0X02", "A0X01", "B1X01"]) == {
        "A0X": ["A0X01", "A0X02"],
        "B1X": ["B1X01"],
    }


def test_split_keeps_last_known_share_within_family() -> None:
    model = ParentSplitModel(FixedModel({"A0X": (0.5, 0.4, 0.6), "B1X": (0.5, 0.4, 0.6)}))
    out = model.project(panel(), 2030)
    # en 2021, A0X01 pèse la moitié de A0X
    assert out["A0X01"].share == pytest.approx(0.25)
    assert out["A0X01"].lower == pytest.approx(0.2)
    assert out["A0X01"].upper == pytest.approx(0.3)
    assert out["B1X01"].share == pytest.approx(0.5)
    assert sum(f.share for f in out.values()) == pytest.approx(1.0)


def test_split_zero_family_gives_zero() -> None:
    p = EmploymentPanel({2021: {"A0X01": 0, "A0X02": 0, "B1X01": 10}})
    model = ParentSplitModel(FixedModel({"A0X": (0.0, 0.0, 0.0), "B1X": (1.0, 1.0, 1.0)}))
    assert model.project(p, 2030)["A0X01"].share == 0.0


def test_borrowed_band_keeps_center_and_takes_zone_ratios() -> None:
    from futurmetiers.domain.subfamilies import BorrowedBand

    center = FixedModel({"A0X": (0.2, 0.2, 0.2)})
    zone = FixedModel({"A0X": (0.1, 0.05, 0.2)})
    p = EmploymentPanel({2021: {"A0X": 1.0}})
    f = BorrowedBand(center, zone).project(p, 2030)["A0X"]
    assert (f.share, f.lower, f.upper) == pytest.approx((0.2, 0.1, 0.4))
