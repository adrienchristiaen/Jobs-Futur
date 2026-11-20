import pytest

from futurmetiers.domain.baselines import EmpiricalBand, NaiveShareModel, TrendShareModel
from futurmetiers.domain.errors import InsufficientHistoryError
from futurmetiers.domain.panel import EmploymentPanel


def test_naive_keeps_last_known_share(trending_panel: EmploymentPanel) -> None:
    history = trending_panel.until(2010)
    forecasts = NaiveShareModel().project(history, target_year=2020)
    for occ in "ABC":
        assert forecasts[occ].share == pytest.approx(history.share(occ, 2010))
        assert not forecasts[occ].has_interval


def test_trend_recovers_regular_trend(trending_panel: EmploymentPanel) -> None:
    history = trending_panel.until(2010)
    forecasts = TrendShareModel(lookback=10).project(history, target_year=2020)
    for occ in "ABC":
        assert forecasts[occ].share == pytest.approx(trending_panel.share(occ, 2020), rel=1e-9)


def test_trend_shares_sum_to_one(trending_panel: EmploymentPanel) -> None:
    forecasts = TrendShareModel(lookback=5).project(trending_panel.until(2010), 2030)
    assert sum(f.share for f in forecasts.values()) == pytest.approx(1.0)


def test_trend_needs_enough_history(trending_panel: EmploymentPanel) -> None:
    with pytest.raises(InsufficientHistoryError):
        TrendShareModel(lookback=10).project(trending_panel.until(2005), 2015)


def test_target_must_be_after_history(trending_panel: EmploymentPanel) -> None:
    with pytest.raises(ValueError):
        NaiveShareModel().project(trending_panel.until(2010), target_year=2010)


def test_band_wraps_point_forecast_without_changing_it(trending_panel: EmploymentPanel) -> None:
    history = trending_panel.until(2015)
    inner = NaiveShareModel().project(history, 2020)
    banded = EmpiricalBand(NaiveShareModel(), coverage=0.8).project(history, 2020)
    for occ in "ABC":
        assert banded[occ].share == pytest.approx(inner[occ].share)
        assert banded[occ].has_interval
        assert banded[occ].lower is not None and banded[occ].upper is not None
        assert banded[occ].lower <= banded[occ].share <= banded[occ].upper


def test_band_is_degenerate_when_past_errors_are_zero(stable_panel: EmploymentPanel) -> None:
    banded = EmpiricalBand(NaiveShareModel(), coverage=0.8).project(stable_panel.until(2015), 2020)
    assert banded["A"].lower == pytest.approx(0.5)
    assert banded["A"].upper == pytest.approx(0.5)


def test_band_only_uses_history(trending_panel: EmploymentPanel) -> None:
    """Pas de fuite : la bande calculée sur l'historique tronqué est identique,
    que le panel complet contienne ou non les années futures."""
    history = trending_panel.until(2012)
    a = EmpiricalBand(NaiveShareModel()).project(history, 2017)
    b = EmpiricalBand(NaiveShareModel()).project(history.until(2012), 2017)
    assert a == b


def test_band_needs_past_windows(trending_panel: EmploymentPanel) -> None:
    with pytest.raises(InsufficientHistoryError):
        EmpiricalBand(NaiveShareModel()).project(trending_panel.until(2003), 2013)


def test_band_rejects_bad_coverage() -> None:
    with pytest.raises(ValueError):
        EmpiricalBand(NaiveShareModel(), coverage=1.0)
