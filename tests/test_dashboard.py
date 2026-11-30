import math

import pytest

from futurmetiers.dashboard import exposed_split, ratio_series, slope_per_year, verdict, yoy


def _h(offers: dict[str, int], seekers: dict[str, int]) -> dict:  # type: ignore[type-arg]
    return {"offers": {"TOFF-CUMUL12MOIS": offers}, "seekers": {"ABC": seekers}}


def test_exposed_half_is_split_at_the_employment_weighted_median() -> None:
    index = {"A": 0.9, "B": 0.5, "C": 0.1}
    weights = {"A": 10.0, "B": 50.0, "C": 40.0}
    assert exposed_split(index, weights) == {"A", "B"}


def test_ratio_series_and_slope() -> None:
    hist = {
        "X1": _h({"2022T4": 100, "2023T4": 50}, {}),
        "Y1": _h({"2022T4": 100, "2023T4": 100}, {}),
    }
    s = ratio_series(hist, {"X1": "X", "Y1": "Y"}, {"X"}, "offers", "TOFF-CUMUL12MOIS")
    assert s["2022T4"] == pytest.approx(0.0)
    assert slope_per_year(s, "2022T4") == pytest.approx(math.log(0.5))


def test_year_on_year_change_of_all_offers() -> None:
    hist = {
        "X1": _h({"2025T2": 100, "2026T2": 80}, {}),
        "Y1": _h({"2025T2": 100, "2026T2": 100}, {}),
    }
    assert yoy(hist) == pytest.approx(-0.1)


def test_verdict_rules() -> None:
    band = (-0.05, 0.05)
    preds = {"ia-rythme": -0.03, "ia-chomage": -0.2}
    assert verdict(0.01, band, preds) == "tendance"
    assert verdict(-0.22, band, preds) == "ia-chomage"
    assert verdict(-0.07, band, preds) == "ia-rythme"
    assert verdict(0.3, band, preds) == "tendance-plus"


def test_seekers_year_on_year_and_threshold() -> None:
    from futurmetiers.dashboard import seekers_threshold, yoy

    hist = {
        "X1": _h({}, {"2025T2": 100, "2026T2": 110}),
        "Y1": _h({}, {"2025T2": 100, "2026T2": 100}),
    }
    assert yoy(hist, "seekers", "ABC") == pytest.approx(0.05)
    # 30 M d'emplois, baisse de 2 % par an, 5 M de demandeurs : +12 % prévus, seuil 6 %
    assert seekers_threshold(30e6, 0.02, 5e6) == pytest.approx(0.06)


def test_global_verdict_v9() -> None:
    from futurmetiers.dashboard import global_verdict

    out = {"offers": "ia-rythme", "seekers": "ia-chomage"}
    calm = {"offers": "tendance", "seekers": "tendance"}
    assert global_verdict(out, s3=-0.14, s4=0.02, threshold=0.06) == "ia-rythme"
    assert global_verdict(calm, s3=-0.05, s4=0.02, threshold=0.06) == "tendance"
    assert global_verdict(calm, s3=-0.20, s4=0.10, threshold=0.06) == "crise"
    assert global_verdict(out, s3=-0.05, s4=0.10, threshold=0.06) == "ia-chomage"
    assert global_verdict(out, s3=-0.20, s4=0.10, threshold=0.06) == "crise-ou-rupture"
    assert (
        global_verdict(
            {"offers": "tendance-plus", "seekers": "tendance"}, s3=0, s4=0, threshold=0.06
        )
        == "tendance"
    )


def test_v10_recession_turns_calm_verdicts_into_crisis() -> None:
    from futurmetiers.dashboard import verdict_v10

    assert verdict_v10("ia-rythme", in_recession=True) == "crise"
    assert verdict_v10("tendance", in_recession=True) == "crise"
    assert verdict_v10("ia-chomage", in_recession=True) == "ia-chomage"
    assert verdict_v10("ia-rythme", in_recession=False) == "ia-rythme"


def test_crisis_starts_with_the_recession_year_or_2027() -> None:
    from futurmetiers.dashboard import crisis_start

    assert crisis_start({"2026T1": -0.2, "2026T2": -0.1}) == 2026
    assert crisis_start({"2026T2": 0.0, "2026T3": -0.2}) == 2027
    assert crisis_start(None) == 2027


def test_v12_concordance_between_exposure_measures() -> None:
    from futurmetiers.dashboard import concordance

    same = {"offers": "ia-rythme", "seekers": "ia-rythme"}
    assert concordance(same, dict(same)) == "concordent"
    assert concordance(same, {"offers": "ia-rythme", "seekers": "tendance"}) == "divergent"


def test_v12_signals_reuse_the_same_placebo_band_with_another_split() -> None:
    from futurmetiers.dashboard import signals_for

    hist = {
        "X1": _h({"2022T4": 100, "2023T4": 50}, {"2022T4": 100, "2023T4": 100}),
        "Y1": _h({"2022T4": 100, "2023T4": 100}, {"2022T4": 100, "2023T4": 100}),
    }
    bands = {"offers": (-0.05, 0.05), "seekers": (-0.05, 0.05)}
    preds = {"ia-rythme": -0.5, "ia-chomage": -2.0}
    out = signals_for(hist, {"X1": "X", "Y1": "Y"}, {"X"}, bands, preds)
    assert out["offers"]["verdict"] == "ia-rythme"
    assert out["seekers"]["verdict"] == "tendance"
    assert out["offers"]["band"] == [-0.05, 0.05]
