import pytest

from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.scenarios import (
    ai_adjustment,
    budget_path,
    crisis_deviation,
    normal_deviation_band,
)


def _panel(shock: float) -> EmploymentPanel:
    """A croît de 2 %/an ; en 2009-2010 A subit un choc `shock`. B est stable."""
    rows = []
    for y in range(2000, 2021):
        a = 100 * 1.02 ** (y - 2000)
        if y in (2009, 2010):
            a *= 1 + shock
        rows += [("A", y, a), ("B", y, 100.0)]
    return EmploymentPanel.from_records(rows)


def test_crisis_deviation_measures_gap_to_pre_crisis_trend() -> None:
    d = crisis_deviation(_panel(-0.10), known_year=2007, horizon=3)
    # tendance amortie de A : 2 %/an amorti ; la valeur 2010 réelle est 10 % sous la tendance non
    # amortie, donc un peu plus que -10 % sous la tendance amortie n'est pas attendu : on vérifie
    # le signe et l'ordre de grandeur, et que B (stable) n'a pas d'écart.
    assert d["A"] < -0.05
    assert d["B"] == pytest.approx(0.0, abs=1e-9)


def test_normal_band_excludes_crisis_years() -> None:
    lo, hi = normal_deviation_band(_panel(-0.5), horizon=3, exclude=range(2007, 2011))["A"]
    assert lo > -0.05 and hi < 0.05


def test_ai_adjustment_is_zero_on_average_and_signed() -> None:
    adj = ai_adjustment({"A": 0.6, "B": 0.0}, {"A": 1.0, "B": 3.0}, beta=0.02, years=5)
    assert adj["A"] < 1 < adj["B"]
    mean_log = (1.0 * __import__("math").log(adj["A"]) + 3.0 * __import__("math").log(adj["B"])) / 4
    assert mean_log == pytest.approx(0.0, abs=1e-12)


def test_budget_freeze_and_cut() -> None:
    base = [(2025, 110.0), (2026, 120.0)]
    assert budget_path(base, now=100.0, public_share=0.0, annual_rate=-0.0135, start=2024) == base
    frozen = budget_path(base, now=100.0, public_share=1.0, annual_rate=0.0, start=2024)
    assert frozen == [(2025, pytest.approx(100.0)), (2026, pytest.approx(100.0))]
    cut = budget_path(base, now=100.0, public_share=0.5, annual_rate=-0.0135, start=2024)
    assert cut[1][1] == pytest.approx(0.5 * 120 + 0.5 * 100 * (1 - 0.0135) ** 2)


def test_beta_from_quartile_gap() -> None:
    from futurmetiers.domain.scenarios import OECD_ANNUAL_GAP, beta_from_reference, quartile_gap

    exposure = {"lo": 0.0, "mid1": 0.2, "mid2": 0.3, "hi": 0.6}
    weights = {"lo": 1.0, "mid1": 1.0, "mid2": 1.0, "hi": 1.0}
    assert quartile_gap(exposure, weights) == pytest.approx(0.6)
    assert beta_from_reference(exposure, weights) == pytest.approx(OECD_ANNUAL_GAP / 0.6)
    assert pytest.approx(__import__("math").log(1.18 / 1.06) / 7) == OECD_ANNUAL_GAP


def test_quartile_gap_is_employment_weighted() -> None:
    from futurmetiers.domain.scenarios import quartile_gap

    # « hi » pèse 50 % de l'emploi : le quart le plus exposé n'est fait que de lui
    gap = quartile_gap({"lo": 0.0, "hi": 0.8, "mid": 0.4}, {"lo": 1.0, "hi": 2.0, "mid": 1.0})
    assert gap == pytest.approx(0.8)
