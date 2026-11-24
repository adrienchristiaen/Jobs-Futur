import math

import pytest

from futurmetiers.dashboard import exposed_split, ratio_series, slope_per_year, verdict, yoy


def _h(offers: dict[str, int], seekers: dict[str, int]) -> dict:  # type: ignore[type-arg]
    return {"offers": {"TOFF-CUMUL12MOIS": offers}, "seekers": {"ABC": seekers}}


def test_exposed_half_is_split_at_the_employment_weighted_median() -> None:
    index = {"A": 0.9, "B": 0.5, "C": 0.1}
    weights = {"A": 10.0, "B": 50.0, "C": 40.0}
    assert exposed_split(index, weights) == {"A", "B"}


def test_ratio_series_and_slope() -> None:
    hist = {
        "X1": _h({"2022T4": 100, "2023T4": 50}, {}),
        "Y1": _h({"2022T4": 100, "2023T4": 100}, {}),
    }
    s = ratio_series(hist, {"X1": "X", "Y1": "Y"}, {"X"}, "offers", "TOFF-CUMUL12MOIS")
    assert s["2022T4"] == pytest.approx(0.0)
    assert slope_per_year(s, "2022T4") == pytest.approx(math.log(0.5))


def test_year_on_year_change_of_all_offers() -> None:
    hist = {
        "X1": _h({"2025T2": 100, "2026T2": 80}, {}),
        "Y1": _h({"2025T2": 100, "2026T2": 100}, {}),
    }
    assert yoy(hist) == pytest.approx(-0.1)


def test_verdict_rules() -> None:
    band = (-0.05, 0.05)
    preds = {"ia-rythme": -0.03, "ia-chomage": -0.2}
    assert verdict(0.01, band, preds) == "tendance"
    assert verdict(-0.22, band, preds) == "ia-chomage"
    assert verdict(-0.07, band, preds) == "ia-rythme"
    assert verdict(0.3, band, preds) == "tendance-plus"
