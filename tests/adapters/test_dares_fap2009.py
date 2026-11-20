import pytest

from futurmetiers.adapters.dares_fap2009 import Fap2009FormatError, extract_fap2009

HEADER = ["Familles professionnelles (FAP 2009)", "", "1982-1984", "1983-1985", "1984-1986"]


def _sheet(*families: list[object]) -> list[list[object]]:
    return [["Titre", "x"], ["", "", "Effectifs"], HEADER, *families]


def test_centered_years_and_values() -> None:
    rows = _sheet(["A0Z - Agriculteurs", "", 10.0, 11.0, 12.0])
    assert extract_fap2009(rows) == [("A0Z", 1983, 10.0), ("A0Z", 1984, 11.0), ("A0Z", 1985, 12.0)]


def test_family_without_any_data_is_excluded() -> None:
    rows = _sheet(["A0Z - Agriculteurs", "", 1.0, 1.0, 1.0], ["X0Z - Clergé", "", " -", " -", " -"])
    assert {code for code, _, _ in extract_fap2009(rows)} == {"A0Z"}


def test_home_help_split_is_merged_into_t2z() -> None:
    rows = _sheet(
        ["T2A - Aides à domicile", "", " -", 4.0, 5.0],
        ["T2B - Assistantes maternelles", "", " -", 6.0, 7.0],
        ["T2Z - Aides à domicile et assistantes maternelles", "", 9.0, " -", " -"],
    )
    assert extract_fap2009(rows) == [("T2Z", 1983, 9.0), ("T2Z", 1984, 10.0), ("T2Z", 1985, 12.0)]


def test_partial_gap_elsewhere_is_an_error() -> None:
    rows = _sheet(["A0Z - Agriculteurs", "", 10.0, " -", 12.0])
    with pytest.raises(Fap2009FormatError, match="A0Z"):
        extract_fap2009(rows)


def test_missing_header_is_an_error() -> None:
    with pytest.raises(Fap2009FormatError, match="en-tête"):
        extract_fap2009([["rien"], ["A0Z - Agriculteurs", "", 1.0]])
