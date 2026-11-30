import pytest

from futurmetiers.metier_counts import fap341_estimates


def test_census_professions_are_spread_over_fine_groups_by_dares_probabilities() -> None:
    counts = {"38G2": 300_000.0, "46E2": 100_000.0}
    rows = [
        ("38G2", "M2X90", 1.0),
        ("46E2", "U1X82c", 0.6),
        ("46E2", "U1X82a", 0.4),
    ]
    est = fap341_estimates(counts, rows)
    assert est["M2X90"] == pytest.approx(300_000)
    assert est["U1X82c"] == pytest.approx(60_000)
    assert est["U1X82a"] == pytest.approx(40_000)


def test_job_estimate_is_its_share_of_the_group_offers_with_a_factor_two_margin() -> None:
    from futurmetiers.metier_counts import offer_estimate

    e = offer_estimate(166_100, offers=2_000, group_offers=20_000)
    assert e == {
        "low": 8_300,
        "mid": 16_600,
        "high": 33_200,
        "share": 0.1,
        "offers": 2_000,
        "group_offers": 20_000,
        "thin": False,
    }


def test_high_bound_never_exceeds_the_group() -> None:
    from futurmetiers.metier_counts import offer_estimate

    e = offer_estimate(10_000, offers=900, group_offers=1_000)
    assert e is not None and e["high"] == 10_000


def test_too_few_offers_gives_no_estimate() -> None:
    from futurmetiers.metier_counts import offer_estimate

    assert offer_estimate(10_000, offers=0, group_offers=500) is None
    assert offer_estimate(10_000, offers=5, group_offers=20) is None


def test_calibration_reports_coverage_and_the_factor_needed_for_70_percent() -> None:
    from futurmetiers.metier_counts import calibrate

    # ratios: 1.0, 1.5, 3.0, 4.0 -> 2 sur 4 dans ×/÷2 ; 70 % demande le 3e ratio (3.0)
    cases = [(100, 100), (150, 100), (100, 300), (400, 100)]
    assert calibrate(cases, factor=2.0) == {"n": 4, "inside": 2, "coverage": 0.5, "factor_70": 3.0}


def test_calibration_report_compares_registry_to_estimates(tmp_path) -> None:  # type: ignore[no-untyped-def]
    import json

    from futurmetiers.metier_counts import calibration_report

    fiches = {
        "K1915": {
            "group": {"code": "L5X91", "people": 100_000},
            "estimate": {"mid": 30_000, "share": 0.4},
        },
        "K1901": {
            "group": {"code": "P3X90a", "people": 30_000},
            "estimate": {"mid": 15_000, "share": 0.5},
        },
    }
    (tmp_path / "K.json").write_text(json.dumps(fiches))
    reg = {
        "professions": [
            {
                "slug": "avocats",
                "label": "Avocats",
                "counts_jan1": {"2021": 70_000, "2022": 72_000},
            },
            {"slug": "notaires", "label": "Notaires", "counts_jan1": {"2022": 16_000}},
        ]
    }
    (tmp_path / "r.json").write_text(json.dumps(reg))
    seekers = {"date": "2026T1", "counts": {"K1915": 10, "K1901": 10}}
    out = calibration_report(tmp_path, tmp_path / "r.json", seekers)
    assert (
        out["offers"]["n"] == 2 and out["offers"]["inside"] == 1
    )  # 72k/30k=2.4 dehors ; 16k/15k dedans
    assert [c["registry"] for c in out["cases"]] == [72_000, 16_000]
    assert out["offers_shared"]["n"] == 2
    assert out["worst"] == {"label": "Avocats", "ratio": 0.42}


def _h(toff12: dict[str, int], abc: dict[str, int]) -> dict:  # type: ignore[type-arg]
    return {"offers": {"TOFF-CUMUL12MOIS": toff12}, "seekers": {"ABC": abc}}


def test_market_series_takes_year_end_points_and_latest_quarter() -> None:
    from futurmetiers.metier_counts import market_series

    hist = {
        "M1811": _h(
            {"2021T4": 5320, "2022T4": 5750, "2023T2": 6480},
            {"2021T4": 470, "2022T4": 510, "2023T2": 610},
        ),
        "M1805": _h({"2021T4": 30000, "2022T4": 40000, "2023T2": 45000}, {}),
    }
    out = market_series(hist, {"M1811": "M2X93", "M1805": "M2X93"})
    m = out["M1811"]
    assert m["periods"] == ["2021T4", "2022T4", "2023T2"]
    assert m["offers"] == [5320, 5750, 6480]
    assert m["seekers"] == [470, 510, 610]
    assert m["share"] == [0.151, 0.126, 0.126]


def test_market_series_skips_codes_without_offers() -> None:
    from futurmetiers.metier_counts import market_series

    assert market_series({"X": _h({}, {})}, {"X": "G"}) == {}


def test_latest_counts_from_history() -> None:
    from futurmetiers.metier_counts import latest_counts

    hist = {
        "datMaj": "2026-09-23",
        "codes": {
            "M1811": _h({"2026T1": 10240, "2026T2": 9840}, {"2026T2": 2090}),
            "M1805": _h({"2026T2": 50000}, {}),
        },
    }
    assert latest_counts(hist, "offers", "TOFF-CUMUL12MOIS") == {
        "date": "2026T2",
        "source": "France Travail, API Marché du travail, mise à jour du 2026-09-23",
        "counts": {"M1811": 9840, "M1805": 50000},
    }


def test_fine_group_series_bridges_both_profession_nomenclatures() -> None:
    from futurmetiers.metier_counts import group_series

    years = {
        2019: {"nomenclature": "PCS2003", "counts": {"388a": 100.0}},
        2022: {"nomenclature": "PCS2020", "counts": {"38G2": 120.0, "38G3": 50.0}},
    }
    to2020 = {"388a": {"38G2": 0.8, "38G3": 0.2}}
    rows = [("38G2", "M2X90", 1.0), ("38G3", "M2X93", 1.0)]
    out = group_series(years, to2020, rows)
    assert out["series"]["M2X90"] == {2019: 80.0, 2022: 120.0}
    assert out["series"]["M2X93"] == {2019: 20.0, 2022: 50.0}
    assert out["break"] == 2022  # premier recensement codé en PCS 2020


def test_history_attaches_group_curve_and_job_estimate_per_year() -> None:
    from futurmetiers.metier_counts import attach_history

    fiche = {
        "group": {"code": "M2X93", "people": 166_100},
        "market": {"periods": ["2021T4", "2022T4", "2026T2"], "share": [0.05, 0.06, 0.09]},
    }
    parts = {"M": {"M1811": fiche}}
    series = {
        "series": {"M2X93": {2019: 150_000.0, 2021: 160_000.0, 2022: 166_100.0}},
        "break": 2021,
    }
    attach_history(parts, series)
    g = fiche["group"]
    assert g["years"] == [2019, 2021, 2022] and g["values"] == [150_000, 160_000, 166_100]
    assert g["break"] == 2021
    # métier seul = groupe de l'année × part des offres de fin d'année (années communes)
    assert fiche["history"] == {"years": [2021, 2022], "mid": [8_000, 10_000]}


def test_no_break_shown_for_series_that_were_not_bridged() -> None:
    from futurmetiers.metier_counts import attach_history

    fiche = {"group": {"code": "M2X93", "people": 1}}
    attach_history(
        {"M": {"M1811": fiche}}, {"series": {"M2X93": {2004: 1.0}}, "break": 2022, "bridged": set()}
    )
    assert fiche["group"]["break"] is None


def test_estimate_flagged_when_the_group_hires_outside_job_offers() -> None:
    from futurmetiers.metier_counts import offer_estimate

    e = offer_estimate(456_500, offers=1_000, group_offers=3_420)
    assert e is not None and e["thin"] is True  # 0,7 % d'offres par emploi : concours, réseau
    e2 = offer_estimate(166_100, offers=2_000, group_offers=20_000)
    assert e2 is not None and e2["thin"] is False


def test_latest_change_compares_the_last_quarter_with_one_year_before() -> None:
    from futurmetiers.metier_counts import latest_change

    offers = {"2025T2": 1000, "2026T1": 900, "2026T2": 1200}
    seekers = {"2025T2": 200, "2026T2": 150}
    out = latest_change(offers, seekers)
    assert out == {
        "period": "2026T2",
        "offers": 1200,
        "offers_yoy": 0.2,
        "seekers": 150,
        "seekers_yoy": -0.25,
        "reliable": True,
    }


def test_latest_change_flags_small_counts_as_unreliable() -> None:
    from futurmetiers.metier_counts import latest_change

    out = latest_change({"2025T2": 40, "2026T2": 60}, {})
    assert out is not None
    assert out["reliable"] is False
    assert out["seekers_yoy"] is None
    assert latest_change({"2026T2": 60}, {}) is None


def test_market_series_carries_the_latest_change() -> None:
    from futurmetiers.metier_counts import market_series

    hist = {
        "A1": {
            "offers": {"TOFF-CUMUL12MOIS": {"2025T2": 1000, "2026T2": 800}},
            "seekers": {"ABC": {"2025T2": 100, "2026T2": 110}},
        }
    }
    m = market_series(hist, {"A1": "G"})["A1"]
    assert m["now"]["offers_yoy"] == -0.2
    assert m["now"]["seekers_yoy"] == 0.1


def test_market_series_keeps_every_quarter_for_the_job_curve() -> None:
    from futurmetiers.metier_counts import market_series

    hist = {
        "A1": {
            "offers": {"TOFF-CUMUL12MOIS": {"2026T2": 800, "2025T2": 1000, "2025T3": 900}},
            "seekers": {"ABC": {"2025T2": 100, "2026T2": 110}},
        }
    }
    q = market_series(hist, {"A1": "G"})["A1"]["quarters"]
    assert q == {
        "periods": ["2025T2", "2025T3", "2026T2"],
        "offers": [1000, 900, 800],
        "seekers": [100, None, 110],
    }
