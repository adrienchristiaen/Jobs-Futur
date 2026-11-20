import pytest

from futurmetiers.domain.backtest import run_backtest
from futurmetiers.domain.baselines import NaiveShareModel, TrendShareModel
from futurmetiers.domain.forecast import Forecast
from futurmetiers.domain.panel import EmploymentPanel


class SpyModel:
    """Modèle espion : vérifie qu'on ne lui montre jamais le futur."""

    name = "spy"

    def __init__(self) -> None:
        self.seen_max_year: int | None = None

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        self.seen_max_year = max(history.years())
        return NaiveShareModel().project(history, target_year)


def test_model_never_sees_the_future(trending_panel: EmploymentPanel) -> None:
    spy = SpyModel()
    run_backtest(spy, trending_panel, origin=2010, horizon=10)
    assert spy.seen_max_year == 2010


def test_data_lag_hides_years_that_were_not_yet_known(trending_panel: EmploymentPanel) -> None:
    """Données lissées : à l'origine 2010, la valeur 2010 contient déjà 2011."""
    spy = SpyModel()
    r = run_backtest(spy, trending_panel, origin=2010, horizon=5, data_lag=1)
    assert spy.seen_max_year == 2009
    assert (r.origin, r.target_year, r.known_year) == (2010, 2015, 2009)


def test_negative_lag_is_rejected(trending_panel: EmploymentPanel) -> None:
    with pytest.raises(ValueError):
        run_backtest(NaiveShareModel(), trending_panel, origin=2010, horizon=5, data_lag=-1)


def test_trend_beats_naive_on_trending_data(trending_panel: EmploymentPanel) -> None:
    naive = run_backtest(NaiveShareModel(), trending_panel, origin=2010, horizon=10)
    trend = run_backtest(TrendShareModel(lookback=10), trending_panel, origin=2010, horizon=10)
    assert trend.sum_abs_diff_pp < naive.sum_abs_diff_pp
    assert trend.sum_abs_diff_pp == pytest.approx(0.0, abs=1e-9)
    assert trend.spearman == pytest.approx(1.0)
    assert naive.spearman is None


def test_result_metadata(trending_panel: EmploymentPanel) -> None:
    r = run_backtest(NaiveShareModel(), trending_panel, origin=2005, horizon=10)
    assert (r.model_name, r.origin, r.target_year, r.n_occupations) == ("naive", 2005, 2015, 3)


def test_target_must_exist(trending_panel: EmploymentPanel) -> None:
    with pytest.raises(KeyError):
        run_backtest(NaiveShareModel(), trending_panel, origin=2015, horizon=10)


def test_only_occupations_present_at_both_ends_are_scored() -> None:
    """Un métier qui disparaît de la nomenclature n'est pas noté (mais signalé)."""
    rows = [("A", y, 10.0) for y in range(2000, 2011)]
    rows += [("B", y, 10.0) for y in range(2000, 2006)]
    rows += [("C", y, 10.0) for y in range(2000, 2011)]
    panel = EmploymentPanel.from_records(rows)
    r = run_backtest(NaiveShareModel(), panel, origin=2005, horizon=5)
    assert r.n_occupations == 2
    assert r.dropped_occupations == ("B",)
