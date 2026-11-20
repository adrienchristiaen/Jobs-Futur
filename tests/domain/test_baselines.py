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


# --- Tendance amortie et combinaison -------------------------------------------------

from futurmetiers.domain.baselines import CombinationModel, DampedTrendShareModel  # noqa: E402


def test_damped_with_zero_phi_is_naive(trending_panel: EmploymentPanel) -> None:
    history = trending_panel.until(2010)
    damped = DampedTrendShareModel(lookback=5, phi=0.0).project(history, 2015)
    naive = NaiveShareModel().project(history, 2015)
    for occ in "ABC":
        assert damped[occ].share == pytest.approx(naive[occ].share)


def test_damped_with_unit_phi_is_trend(trending_panel: EmploymentPanel) -> None:
    history = trending_panel.until(2010)
    damped = DampedTrendShareModel(lookback=5, phi=1.0).project(history, 2015)
    trend = TrendShareModel(lookback=5).project(history, 2015)
    for occ in "ABC":
        assert damped[occ].share == pytest.approx(trend[occ].share)


def test_damped_lies_between_naive_and_trend(trending_panel: EmploymentPanel) -> None:
    history = trending_panel.until(2010)
    naive = NaiveShareModel().project(history, 2020)["A"].share
    trend = TrendShareModel(lookback=5).project(history, 2020)["A"].share
    damped = DampedTrendShareModel(lookback=5, phi=0.8).project(history, 2020)["A"].share
    assert naive < damped < trend


def test_damped_rejects_bad_phi() -> None:
    with pytest.raises(ValueError):
        DampedTrendShareModel(lookback=5, phi=1.2)


def test_damped_name() -> None:
    assert DampedTrendShareModel(lookback=5, phi=0.8).name == "damped5"


def test_combination_of_identical_models_is_the_model(trending_panel: EmploymentPanel) -> None:
    history = trending_panel.until(2010)
    combo = CombinationModel((TrendShareModel(5), TrendShareModel(5))).project(history, 2015)
    trend = TrendShareModel(5).project(history, 2015)
    for occ in "ABC":
        assert combo[occ].share == pytest.approx(trend[occ].share)


def test_combination_lies_between_its_members(trending_panel: EmploymentPanel) -> None:
    history = trending_panel.until(2010)
    combo = CombinationModel((NaiveShareModel(), TrendShareModel(5))).project(history, 2020)
    naive = NaiveShareModel().project(history, 2020)["A"].share
    trend = TrendShareModel(5).project(history, 2020)["A"].share
    assert naive < combo["A"].share < trend
    assert sum(f.share for f in combo.values()) == pytest.approx(1.0)


def test_combination_needs_members() -> None:
    with pytest.raises(ValueError):
        CombinationModel(())
