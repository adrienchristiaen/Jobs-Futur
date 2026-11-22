from futurmetiers.domain.baselines import NaiveShareModel
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.professions_build import dares_counts, profession_rows


def entry(counts: dict[str, float]) -> dict:
    return {
        "slug": "avocats",
        "label": "Avocats",
        "sub": "L5X91",
        "counts_jan1": counts,
        "sources": [],
        "studies": [],
    }


def test_january_count_goes_to_previous_dares_year() -> None:
    assert dares_counts(entry({"2024": 75681})) == {2023: 75681.0}


def test_rows_carry_history_and_flag_untested_professions() -> None:
    fine = EmploymentPanel({y: {"L5X91": 200.0, "L5X92": 100.0} for y in range(2010, 2024)})
    rows, meta = profession_rows(fine, [entry({"2024": 500})], NaiveShareModel(), 2030)
    p = rows["L5X91"][0]
    assert p["history"] == [[2024, 500]] and p["basis"] == "jan1"
    assert p["tested"] is False and p["outlook"] == []
    assert meta == {"professions": []}


def test_yearly_counts_keep_their_year() -> None:
    e = {"counts_year": {"2021": 10}}
    assert dares_counts(e) == {2021: 10.0}


def test_series_with_gaps_get_no_projection_and_a_reason() -> None:
    fine = EmploymentPanel({y: {"L5X91": 200.0, "L5X92": 100.0} for y in range(2004, 2024)})
    e = entry({"2006": 50, "2007": 52, "2020": 60, "2021": 61})
    rows, _ = profession_rows(fine, [e], NaiveShareModel(), 2030)
    p = rows["L5X91"][0]
    assert p["outlook"] == [] and p["tested"] is False
    assert p["no_projection"] == "gaps"


def test_registry_bigger_than_dares_gives_incompatible_reason() -> None:
    fine = EmploymentPanel({y: {"L5X91": 20.0, "L5X92": 100.0} for y in range(2004, 2024)})
    rows, _ = profession_rows(
        fine, [entry({str(y): 50 for y in range(2005, 2025)})], NaiveShareModel(), 2030
    )
    assert rows["L5X91"][0]["no_projection"] == "incompatible"
