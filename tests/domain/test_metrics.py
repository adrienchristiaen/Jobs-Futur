import pytest

from futurmetiers.domain.forecast import Forecast
from futurmetiers.domain.metrics import (
    direction_accuracy,
    interval_coverage,
    spearman,
    sum_abs_share_diff_pp,
)


def _f(occ: str, share: float, lo: float | None = None, hi: float | None = None) -> Forecast:
    return Forecast(occupation=occ, target_year=2020, share=share, lower=lo, upper=hi)


def test_sum_abs_diff_in_percentage_points() -> None:
    forecasts = {"A": _f("A", 0.50), "B": _f("B", 0.50)}
    actual = {"A": 0.60, "B": 0.40}
    assert sum_abs_share_diff_pp(forecasts, actual) == pytest.approx(20.0)


def test_metrics_reject_mismatched_occupations() -> None:
    with pytest.raises(ValueError):
        sum_abs_share_diff_pp({"A": _f("A", 0.5)}, {"B": 0.5})


def test_direction_accuracy() -> None:
    base = {"A": 0.5, "B": 0.3, "C": 0.2}
    forecasts = {"A": _f("A", 0.6), "B": _f("B", 0.2), "C": _f("C", 0.2)}
    actual = {"A": 0.55, "B": 0.35, "C": 0.10}
    # A : hausse prévue, hausse réelle -> juste ; B : baisse prévue, hausse réelle -> faux ;
    # C : stable prévu, baisse réelle -> faux
    assert direction_accuracy(forecasts, base, actual) == pytest.approx(1 / 3)


def test_direction_tolerance_counts_tiny_moves_as_stable() -> None:
    base = {"A": 0.5}
    assert direction_accuracy({"A": _f("A", 0.5)}, base, {"A": 0.5000001}) == 1.0


def test_spearman_perfect_and_inverse() -> None:
    assert spearman([1, 2, 3], [10, 20, 30]) == pytest.approx(1.0)
    assert spearman([1, 2, 3], [30, 20, 10]) == pytest.approx(-1.0)


def test_spearman_handles_ties() -> None:
    assert spearman([1, 1, 2], [1, 2, 3]) == pytest.approx(0.8660254, rel=1e-6)


def test_spearman_undefined_when_constant() -> None:
    assert spearman([1, 1, 1], [1, 2, 3]) is None


def test_interval_coverage() -> None:
    forecasts = {
        "A": _f("A", 0.5, 0.4, 0.6),
        "B": _f("B", 0.3, 0.25, 0.35),
        "C": _f("C", 0.2),
    }
    actual = {"A": 0.55, "B": 0.40, "C": 0.2}
    assert interval_coverage(forecasts, actual) == pytest.approx(0.5)


def test_interval_coverage_none_without_intervals() -> None:
    assert interval_coverage({"A": _f("A", 0.5)}, {"A": 0.5}) is None
