import math

import pytest

from futurmetiers.domain.baselines import NaiveShareModel
from futurmetiers.domain.long_horizon import HorizonRow, ScaledBand, horizon_verdict
from futurmetiers.domain.panel import EmploymentPanel


def panel() -> EmploymentPanel:
    data = {}
    for y in range(1990, 2011):
        t = y - 1990
        data[y] = {
            "A": 100.0 * 1.03**t * (1.02 if t % 2 else 0.98),
            "B": 100.0,
            "C": 50.0 * 0.99**t,
        }
    return EmploymentPanel(data)


def test_scaled_band_widens_with_the_horizon() -> None:
    p = panel().until(2005)
    short = ScaledBand(NaiveShareModel(), base_horizon=5, power=0.5).project(p, 2010)
    long = ScaledBand(NaiveShareModel(), base_horizon=5, power=0.5).project(p, 2025)
    width = lambda f: math.log(f.upper / f.lower)  # noqa: E731
    assert width(long["A"]) == pytest.approx(width(short["A"]) * math.sqrt(4), rel=1e-6)


def test_scaled_band_power_one_is_linear() -> None:
    p = panel().until(2005)
    a = ScaledBand(NaiveShareModel(), power=1.0).project(p, 2010)["A"]
    b = ScaledBand(NaiveShareModel(), power=1.0).project(p, 2020)["A"]
    assert math.log(b.upper / b.share) == pytest.approx(3 * math.log(a.upper / a.share), rel=1e-6)


def row(wins: bool, rho: float, cov: float | None, width: float | None) -> HorizonRow:
    return HorizonRow("s", 2000, 10, 9.0 if wins else 11.0, 10.0, rho, 0.6, cov, width)


def test_verdict_shows_a_number_only_if_every_rule_passes() -> None:
    good = [row(True, 0.3, 0.8, 1.6)] * 3
    assert horizon_verdict(good)["show_number"] is True


@pytest.mark.parametrize(
    "rows, reason",
    [
        ([row(True, 0.3, 0.8, 1.6), row(False, 0.3, 0.8, 1.6), row(False, 0.3, 0.8, 1.6)], "naïf"),
        ([row(True, -0.1, 0.8, 1.6)] * 3, "rang"),
        ([row(True, 0.3, 0.55, 1.6)] * 3, "couverture"),
        ([row(True, 0.3, 0.8, 2.5)] * 3, "large"),
        ([row(True, 0.3, None, None)] * 3, "couverture"),
    ],
)
def test_verdict_explains_why_no_number(rows: list[HorizonRow], reason: str) -> None:
    v = horizon_verdict(rows)
    assert v["show_number"] is False and any(reason in r for r in v["reasons"])


def test_switch_uses_the_short_model_then_the_long_one() -> None:
    from futurmetiers.domain.long_horizon import HorizonSwitch

    class Tag:
        def __init__(self, name: str) -> None:
            self.name = name

        def project(self, history: EmploymentPanel, target_year: int) -> dict:
            return {"who": self.name}

    model = HorizonSwitch(Tag("court"), Tag("long"), max_short=6)  # type: ignore[arg-type]
    p = panel().until(2005)
    assert model.project(p, 2011) == {"who": "court"}
    assert model.project(p, 2012) == {"who": "long"}
