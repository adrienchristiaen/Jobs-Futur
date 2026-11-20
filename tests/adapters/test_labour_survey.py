from futurmetiers.adapters.labour_survey import aggregate_survey


def test_keeps_employed_non_apprentices_with_a_precise_occupation() -> None:
    rows = [
        # année, trimestre, isco2, âge, statut détaillé, activité, poids
        ("2023", "1", "41", "15", "21", "1", 2.0),
        ("2023", "1", "41", "15", "24", "1", 5.0),  # apprenti : exclu
        ("2023", "1", "41", "25", "21", "2", 5.0),  # chômeur : exclu
        ("2023", "1", "40", "25", "21", "1", 5.0),  # profession imprécise : exclue
        ("2023", "1", "41", "25", "22", "1", 3.0),
        ("2023", "1", "41", "50", "21", "1", 9.0),  # 50 ans et plus : hors comparaison
    ]
    cells = aggregate_survey(rows)
    assert cells == {("2023T1", "41", "young"): 2.0, ("2023T1", "41", "adult"): 3.0}


def test_survey_files_skip_years_without_international_codes(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from futurmetiers.scenario_build import survey_files

    for year in ("2020", "2021"):
        (tmp_path / f"y{year}").mkdir()
        (tmp_path / f"y{year}" / f"FD_EEC_{year}.csv").write_text("x")
    assert [y for y, _ in survey_files(tmp_path)] == ["2021"]
