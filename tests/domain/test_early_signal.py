import math

import pytest

from futurmetiers.domain.early_signal import (
    did_series,
    group_exposure,
    read_signal,
    tercile_groups,
)


def test_group_exposure_is_employment_weighted() -> None:
    counts = {"4110": 300.0, "4120": 100.0, "9112": 100.0}
    gradients = {"4110": 4, "4120": 2}
    exp = group_exposure(counts, gradients, digits=2)
    assert exp["41"] == pytest.approx((300 * 1.0 + 100 * 0.5) / 400)
    assert exp["91"] == 0.0


def test_terciles_split_employment_not_group_count() -> None:
    index = {"a": 0.0, "b": 0.1, "c": 0.5, "d": 0.9}
    weights = {"a": 1.0, "b": 1.0, "c": 1.0, "d": 3.0}
    groups = tercile_groups(index, weights)
    assert groups["d"] == "high"  # pèse la moitié de l'emploi à lui seul
    assert groups["a"] == "low"


def _cells(young_high: float) -> dict[tuple[str, str, str], float]:
    return {
        ("t1", "high", "young"): 10.0,
        ("t1", "high", "adult"): 100.0,
        ("t1", "low", "young"): 20.0,
        ("t1", "low", "adult"): 100.0,
        ("t2", "high", "young"): young_high,
        ("t2", "high", "adult"): 100.0,
        ("t2", "low", "young"): 20.0,
        ("t2", "low", "adult"): 100.0,
    }


def test_did_is_zero_without_change_and_negative_when_young_drop() -> None:
    flat = did_series(_cells(10.0), baseline=["t1"])
    assert flat["t2"] == pytest.approx(0.0)
    drop = did_series(_cells(8.0), baseline=["t1"])
    assert drop["t2"] == pytest.approx(math.log(0.8))


def test_read_signal_against_pre_period_range() -> None:
    series = {"p1": 0.01, "p2": -0.02, "q1": -0.05, "q2": -0.06}
    r = read_signal(series, pre=["p1", "p2"], post=["q1", "q2"])
    assert r["verdict"] == "signal"
    assert r["post_mean"] == pytest.approx(-0.055)
    r2 = read_signal({"p1": 0.01, "p2": -0.02, "q1": 0.0}, pre=["p1", "p2"], post=["q1"])
    assert r2["verdict"] == "pas de signal"
