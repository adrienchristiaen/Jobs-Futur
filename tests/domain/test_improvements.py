import math

import pytest

from futurmetiers.domain.baselines import DampedTrendShareModel, NaiveShareModel
from futurmetiers.domain.forecast import Forecast
from futurmetiers.domain.improvements import (
    FamilyBand,
    ShrunkDampedModel,
    interval_score,
    is_public,
    shrink_slopes,
    volatility,
)
from futurmetiers.domain.panel import EmploymentPanel


def panel() -> EmploymentPanel:
    data = {}
    for y in range(1990, 2011):
        t = y - 1990
        data[y] = {
            "A1": 100.0 * 1.03**t,
            "A2": 100.0 * 1.01**t * (1.15 if t % 2 else 0.87),  # bruité
            "B1": 300.0,
            "W0X": 200.0 * 1.005**t,
        }
    return EmploymentPanel(data)


def test_public_families_are_known_by_code() -> None:
    assert is_public("W0X") and is_public("V1X") and is_public("P4X") and is_public("T2A")
    assert not is_public("M2X") and not is_public("T4X")


def test_noisy_family_is_more_volatile() -> None:
    v = volatility(panel(), 2010, 10)
    assert v["A2"] > 5 * v["A1"]


def test_shrinkage_pulls_noisy_slopes_to_their_domain() -> None:
    slopes = {"A1": 0.03, "A2": -0.05, "B1": 0.0}
    noise = {"A1": 1e-6, "A2": 0.01, "B1": 1e-6}
    out = shrink_slopes(slopes, noise)
    assert out["A1"] == pytest.approx(0.03, abs=0.002)  # précis : presque inchangé
    assert out["A2"] > -0.01  # bruité : nettement rapproché du métier précis de son domaine
    assert out["B1"] == 0.0  # seul de son domaine : inchangé


def test_shrunk_model_projects_valid_shares() -> None:
    out = ShrunkDampedModel().project(panel().until(2005), 2010)
    assert sum(f.share for f in out.values()) == pytest.approx(1.0)


def test_family_band_is_wider_for_noisy_and_never_narrower_for_public() -> None:
    base = FamilyBand(DampedTrendShareModel(), public_floor=False).project(
        panel().until(2005), 2015
    )
    width = {k: math.log(f.upper / f.lower) for k, f in base.items()}
    assert width["A2"] > width["A1"]
    floored = FamilyBand(DampedTrendShareModel()).project(panel().until(2005), 2015)
    pooled = FamilyBand(DampedTrendShareModel(), scale_by_family=False).project(
        panel().until(2005), 2015
    )
    w_pub = math.log(floored["W0X"].upper / floored["W0X"].lower)
    w_pool = math.log(pooled["W0X"].upper / pooled["W0X"].lower)
    assert w_pub >= w_pool - 1e-9


def test_interval_score_rewards_narrow_bands_that_still_contain_the_truth() -> None:
    narrow = {"A": Forecast("A", 2010, 0.5, 0.45, 0.55)}
    wide = {"A": Forecast("A", 2010, 0.5, 0.2, 0.8)}
    miss = {"A": Forecast("A", 2010, 0.5, 0.48, 0.52)}
    truth = {"A": 0.5}
    assert interval_score(narrow, truth) < interval_score(wide, truth)
    assert interval_score(miss, {"A": 0.7}) > interval_score(wide, {"A": 0.7})


def test_naive_inner_is_supported() -> None:
    out = FamilyBand(NaiveShareModel()).project(panel().until(2005), 2010)
    assert set(out) == {"A1", "A2", "B1", "W0X"}
