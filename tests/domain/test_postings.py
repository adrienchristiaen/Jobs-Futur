import math

from futurmetiers.domain.postings import (
    category_exposure,
    change_since,
    gap_series,
    monthly_means,
    read_gap,
)


def test_monthly_means_average_daily_points() -> None:
    rows = [("2022-01-01", 100.0), ("2022-01-15", 110.0), ("2022-02-01", 90.0)]
    assert monthly_means(rows) == {"2022-01": 105.0, "2022-02": 90.0}


def test_category_exposure_is_the_mean_of_its_families() -> None:
    mapping = {"IT": ["M1X", "M2X"], "Care": ["V1X"], "None": []}
    exposure = {"M1X": 0.5, "M2X": 0.7, "V1X": 0.0}
    assert category_exposure(mapping, exposure) == {"IT": 0.6, "Care": 0.0}


def test_change_since_reference_month() -> None:
    assert math.isclose(change_since({"2022-11": 100.0, "2026-11": 80.0}, "2022-11"), -0.2)


def months(start_year: int, n: int) -> list[str]:
    return [f"{start_year + i // 12}-{i % 12 + 1:02d}" for i in range(n)]


def test_gap_is_exposed_minus_less_exposed_12_month_log_change() -> None:
    ms = months(2021, 24)
    series = {
        "A": {m: 100.0 * (2.0 if i >= 12 else 1.0) for i, m in enumerate(ms)},
        "B": {m: 100.0 for m in ms},
    }
    gaps = gap_series(series, {"A": 0.9, "B": 0.1})
    assert math.isclose(gaps["2022-01"], math.log(2.0))
    assert "2021-12" not in gaps


def test_read_gap_flags_a_signal_below_the_pre_range() -> None:
    gaps = {f"2022-{m:02d}": 0.0 + 0.01 * (m % 2) for m in range(1, 12)}
    gaps.update({f"2026-{m:02d}": -0.2 for m in range(1, 12)})
    reading = read_gap(gaps, pre=("2022-01", "2022-11"))
    assert reading["verdict"] == "signal"
    assert reading["pre_low"] == 0.0 and reading["months_below"] == 11


def test_read_gap_says_no_signal_inside_the_range() -> None:
    gaps = {f"2022-{m:02d}": (-0.1 if m % 2 else 0.1) for m in range(1, 12)}
    gaps.update({f"2026-{m:02d}": 0.0 for m in range(1, 12)})
    assert read_gap(gaps, pre=("2022-01", "2022-11"))["verdict"] == "aucun"
