from futurmetiers.adapters.insee_bdm import GROWTH, LEVEL, latest_dataflow, parse_series, pick
from futurmetiers.dashboard import recession

XML = (
    f'<x><Series IDBANK="1" TITLE_FR="Comptes trimestriels (base 2020) - {GROWTH}" FREQ="T">'
    '<Obs TIME_PERIOD="2026-Q3" OBS_VALUE="-0.2"/><Obs TIME_PERIOD="2026-Q2" OBS_VALUE="0.0"/>'
    f'</Series><Series IDBANK="2" TITLE_FR="{LEVEL}">'
    '<Obs TIME_PERIOD="2026-Q3" OBS_VALUE="662622"/></Series></x>'
)


def test_newest_base_is_chosen_whatever_its_year() -> None:
    ids = ["CNT-2014-PIB-EQB-RF", "CNT-2020-PIB-EQB-RF", "CNT-2020-CB", "CNA-2020-PIB"]
    assert latest_dataflow(ids) == "CNT-2020-PIB-EQB-RF"
    assert latest_dataflow([*ids, "CNT-2025-PIB-EQB-RF"]) == "CNT-2025-PIB-EQB-RF"


def test_series_found_by_title_not_by_number() -> None:
    series = parse_series(XML)
    growth = pick(series, GROWTH)
    assert growth == {"2026T3": -0.2, "2026T2": 0.0}
    level = pick(series, LEVEL, exact=True)
    assert level == {"2026T3": 662622.0}


def test_recession_needs_two_negative_quarters_in_a_row() -> None:
    assert recession({"2026T1": -0.2, "2026T2": 0.0, "2026T3": -0.2}) == (False, None)
    assert recession({"2026T1": -0.2, "2026T2": -0.1, "2026T3": -0.2}) == (True, "2026T1")
    assert recession({"2026T2": 0.1, "2026T3": -0.1, "2026T4": -0.3}) == (True, "2026T3")
