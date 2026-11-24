from pathlib import Path

from futurmetiers.manual_files import find_latest, find_named


def _touch(folder: Path, *names: str) -> None:
    for n in names:
        (folder / n).write_bytes(b"")


def test_same_file_family_newest_years_win_whatever_the_upload_prefix(tmp_path: Path) -> None:
    _touch(
        tmp_path,
        "Kin_sith_rapeutes_RPPS_2017-2026.xlsx",
        "3f2a9c1b-Kin_sith_rapeutes_RPPS_2017-2027_1.xlsx",
        "Kin_sith_rapeutes_ADELI_2012-2016.xlsx",
    )
    found = find_latest(tmp_path, "Kin_sith_rapeutes_RPPS_2017-2026.xlsx")
    assert found is not None and found.name == "3f2a9c1b-Kin_sith_rapeutes_RPPS_2017-2027_1.xlsx"
    assert find_latest(tmp_path, "Orthophonistes_ADELI_2012-2024.xlsx") is None


def test_dares_files_found_by_keyword(tmp_path: Path) -> None:
    _touch(tmp_path, "Dynamique_de_lemploi_-_effectifs_de_2004___2025.xlsx", "autre.xlsx")
    found = find_named(tmp_path, "Dynamique_de_lemploi")
    assert found is not None and found.name.startswith("Dynamique")
    assert find_named(tmp_path, "souhait_de_changement") is None


def test_catalogue_titles_match_the_reference_names() -> None:
    from futurmetiers.manual_files import pick_latest

    titles = [
        "Kinésithérapeutes RPPS 2017-2024.xlsx",
        "Kinésithérapeutes RPPS 2017-2026.xlsx",
        "Psychologues ADELI 2012-2024 .xlsx",
        "Lisez-moi.pdf",
    ]
    assert pick_latest(titles, "Kin_sith_rapeutes_RPPS_2017-2026.xlsx") == titles[1]
    assert pick_latest(titles, "Psychologues_ADELI_2012-2024.xlsx") == titles[2]
    assert pick_latest(titles, "Orthophonistes_ADELI_2012-2024.xlsx") is None
