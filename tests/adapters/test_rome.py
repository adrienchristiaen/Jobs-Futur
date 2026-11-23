from pathlib import Path

import pytest

from futurmetiers.adapters.rome import read_dares_rome_fap, read_mobilities


def test_dares_table_splits_qualification_levels_equally(tmp_path: Path) -> None:
    path = tmp_path / "t.csv"
    lines = ["ROME;Intitule_ROME;Qualif;FAP341;Intitule_FAP341"]
    lines += [f"A1101;Conduite;{q};A0X43;Conducteurs" for q in range(9)]
    lines += ["A1101;Conduite;9;A2X90;Ingénieurs"]
    path.write_bytes("\r\n".join(lines).encode("cp1252"))
    split = read_dares_rome_fap(path)
    assert split["A1101"] == pytest.approx({"A0X": 0.9, "A2X": 0.1})


def test_mobilities_are_mapped_to_parent_sheets(tmp_path: Path) -> None:
    codes = tmp_path / "codes.csv"
    codes.write_text(
        '"code_rome","code_fiche_metier","code_ogr","libelle_rome","transition_eco",'
        '"transition_num","transition_demo","emploi_reglemente","emploi_cadre","code_rome_parent"\n'
        '"A1101","1","1","x","","","","","","A1101"\n'
        '"A1102","2","2","y","","","","","","A1101"\n'
        '"B1101","3","3","z","","","","","","B1101"\n',
        encoding="utf-8",
    )
    mob = tmp_path / "mob.csv"
    mob.write_text(
        '"code_rome","code_rome_cible","numero_ordre"\n"A1102","B1101","1"\n"A1102","A1101","2"\n',
        encoding="utf-8",
    )
    # A1102 → A1101 devient une boucle sur la même fiche parente : écartée
    assert read_mobilities(mob, codes) == [("A1101", "B1101")]


def test_job_titles_go_to_the_family_matching_their_level(tmp_path: Path) -> None:
    from futurmetiers.adapters.rome import build_title_index

    table = tmp_path / "t.csv"
    lines = ["ROME;Intitule_ROME;Qualif;FAP341;Intitule_FAP341"]
    lines += [f"M1802;Expertise SI;{q};M1X81a;Techniciens" for q in range(9)]
    lines += ["M1802;Expertise SI;9;M2X93;Ingénieurs"]
    table.write_bytes("\r\n".join(lines).encode("cp1252"))
    titles = tmp_path / "a.csv"
    titles.write_text(
        '"code_ogr","libelle_appellation_long","libelle_appellation_court","code_rome",'
        '"transition_eco","transition_num","transition_demo","emploi_reglemente","emploi_cadre",'
        '"classification","origine","code_rome_parent","peu_usite"\n'
        '"1","Data engineer","Data engineer","M1811","","","","","O","","","M1802","N"\n'
        '"2","Technicien support","Technicien support","M1802","","","","","","","","M1802","N"\n'
        '"3","Vieux métier","Vieux métier","M1802","","","","","","","","M1802","O"\n'
        '"4","Inconnu","Inconnu","Z9999","","","","","","","","Z9999","N"\n',
        encoding="utf-8",
    )
    index = build_title_index(titles, table)
    assert index == [["Data engineer", "M2X", "M1811"], ["Technicien support", "M1X", "M1802"]]
    fine = build_title_index(titles, table, digits=5)
    assert fine == [["Data engineer", "M2X93", "M1811"], ["Technicien support", "M1X81", "M1802"]]
