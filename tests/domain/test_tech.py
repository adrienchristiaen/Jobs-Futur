import math

import pytest

from futurmetiers.domain.baselines import NaiveShareModel
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.tech import TechChannel, ols_slope, share_growth, standardize


def test_standardize() -> None:
    z = standardize({"a": 1.0, "b": 3.0})
    assert z == {"a": -1.0, "b": 1.0}


def test_ols_slope_and_error() -> None:
    slope, se = ols_slope([0.0, 1.0, 2.0, 3.0], [1.0, 3.0, 5.0, 7.0])
    assert slope == pytest.approx(2.0) and se == pytest.approx(0.0, abs=1e-9)


def test_share_growth() -> None:
    p = EmploymentPanel({2000: {"a": 50.0, "b": 50.0}, 2010: {"a": 25.0, "b": 75.0}})
    g = share_growth(p, 2000, 2010)
    assert g["a"] == pytest.approx(math.log(0.25 / 0.5) / 10)


def routine_panel() -> EmploymentPanel:
    # le métier routinier « r » perd 3 % de part par an, le non routinier « n » en gagne
    data = {}
    for y in range(1990, 2011):
        r = 100.0 * 0.97 ** (y - 1990)
        data[y] = {"r": r, "n": 200.0 - r}
    return EmploymentPanel(data)


def test_channel_learns_what_the_naive_model_misses() -> None:
    p = routine_panel()
    z = {"r": 1.0, "n": -1.0}
    base = NaiveShareModel().project(p.until(2005), 2010)
    adj = TechChannel(NaiveShareModel(), z).project(p.until(2005), 2010)
    truth = p.shares(2010)
    assert abs(adj["r"].share - truth["r"]) < abs(base["r"].share - truth["r"])
    assert sum(f.share for f in adj.values()) == pytest.approx(1.0)
