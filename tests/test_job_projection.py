import math

import pytest

from futurmetiers.domain.job_projection import backtest, damp, own_slope, project


def test_damping_caps_the_own_dynamic_at_four_years_of_slope() -> None:
    assert damp(0) == 0
    assert damp(1) == pytest.approx(0.8)
    assert damp(5) == pytest.approx(0.8 * (1 - 0.8**5) / 0.2)
    assert damp(200) == pytest.approx(4.0)


def test_own_slope_uses_the_last_four_years_and_is_capped() -> None:
    shares = {
        2018: 9.0,
        2021: 0.1,
        2022: 0.1 * math.e**0.1,
        2023: 0.1 * math.e**0.2,
        2024: 0.1 * math.e**0.3,
    }
    assert own_slope(shares) == pytest.approx(0.1)
    assert own_slope({2023: 0.1, 2024: 0.5}) == 0.25
    assert own_slope({2024: 0.1}) == 0.0


def test_projection_follows_the_family_from_today_with_damped_own_dynamic() -> None:
    family = [[2026, 100.0], [2027, 110.0], [2030, 120.0]]
    out = dict(project(1000.0, 2026, family, 0.0, until=2030))
    assert out[2026] == 1000
    assert out[2027] == pytest.approx(1100)
    assert out[2030] == pytest.approx(1200)
    out = dict(project(1000.0, 2026, family, 0.1, until=2030))
    assert out[2027] == pytest.approx(1100 * math.exp(0.1 * 0.8), abs=1)
    assert 2028 in out  # années manquantes de la famille : interpolées


def test_backtest_keeps_the_own_dynamic_only_if_it_lowers_the_median_error() -> None:
    years = range(2004, 2025)
    family = {y: 100_000.0 for y in years}
    rising = {y: 10_000.0 * 1.05 ** (y - 2004) for y in years}  # part qui monte régulièrement
    groups = {"F0A01": rising, "F0A02": {y: 20_000.0 for y in years}}
    report = backtest(groups, {"F0A": family})
    assert report["m1"] < report["m0"]
    assert report["keep"] is True
    assert report["n"] == 2 * 13
