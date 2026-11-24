from pathlib import Path

from futurmetiers.adapters.rome_fiches import build_fiches


def write(path: Path, name: str, text: str) -> None:
    (path / name).write_text(text, encoding="utf-8")


def test_fiche_has_texts_core_skills_first_and_contexts(tmp_path: Path) -> None:
    write(
        tmp_path,
        "unix_referentiel_code_rome_v462_utf8.csv",
        '"code_rome","code_fiche_metier","code_ogr","libelle_rome","transition_eco","transition_num","transition_demo","emploi_reglemente","emploi_cadre","code_rome_parent"\n'
        '"M1811","1","1","Data engineer","Emploi Blanc","O","","","O","M1802"\n',
    )
    write(
        tmp_path,
        "unix_texte_v462_utf8.csv",
        '"code_rome","code_compo_bloc","libelle_type_texte","position_phrase","libelle_texte"\n'
        '"M1811","3","definition","2","Industrialise les données."\n'
        '"M1811","3","definition","1","Collecte des données."\n'
        '"M1811","4","acces_metier","1","Bac + 5."\n',
    )
    write(
        tmp_path,
        "unix_item_v462_utf8.csv",
        '"code_ogr","libelle","code_rubrique"\n"10","Modéliser une base","1"\n'
        '"11","Rédiger","1"\n"12","Python","3"\n"13","Télétravail possible",""\n',
    )
    write(
        tmp_path,
        "unix_coherence_item_v462_utf8.csv",
        '"code_rome","code_ogr","coeur_metier"\n"M1811","11",""\n"M1811","10","Principale"\n"M1811","12",""\n"M1811","13",""\n',
    )
    f = build_fiches(tmp_path)["M1811"]
    assert f["label"] == "Data engineer" and f["cadre"] and not f["reglemente"]
    assert f["definition"] == ["Collecte des données.", "Industrialise les données."]
    assert f["acces"] == ["Bac + 5."]
    assert f["savoir_faire"] == ["Modéliser une base", "Rédiger"]
    assert f["coeur"] == ["Modéliser une base"]
    assert f["savoirs"] == ["Python"]
    assert f["contextes"] == ["Télétravail possible"]


def test_split_by_domain_keeps_only_indexed_fiches_with_their_subfamily() -> None:
    from futurmetiers.adapters.rome_fiches import split_by_domain

    fiches = {
        "M1811": {"label": "Data engineer"},
        "A1101": {"label": "Conducteur"},
        "B1101": {"label": "x"},
    }
    titles = [
        ["Data engineer", "M2X93", "M1811"],
        ["Big data engineer", "M2X93", "M1811"],
        ["Conducteur", "A0X40", "A1101"],
    ]
    parts = split_by_domain(fiches, titles)
    assert set(parts) == {"M", "A"}
    assert parts["M"]["M1811"]["sub"] == "M2X93"
    assert parts["M"]["M1811"]["titles"] == ["Data engineer", "Big data engineer"]


def test_fiche_gets_its_finest_statistical_group_and_estimate() -> None:
    from futurmetiers.adapters.rome_fiches import split_by_domain

    fiches = {"E1205": {"label": "Réalisation de contenus multimédias"}}
    titles = [["UX designer", "U1X82", "E1205"]]
    fine = [["UX designer", "U1X82c", "E1205"]]
    parts = split_by_domain(
        fiches,
        titles,
        fine,
        {"U1X82c": 61_234.0},
        {"U1X82c": "Concepteur et réalisateur multimédia"},
    )
    g = parts["E"]["E1205"]["group"]
    assert g == {
        "code": "U1X82c",
        "label": "Concepteur et réalisateur multimédia",
        "people": 61_200,
    }


def test_job_alone_is_estimated_from_its_share_of_group_offers() -> None:
    from futurmetiers.adapters.rome_fiches import split_by_domain

    fiches = {"M1811": {"label": "Data engineer"}, "M1801": {"label": "Admin SI"}}
    titles = [["Data engineer", "M2X93", "M1811"], ["Admin", "M2X93", "M1801"]]
    fine = [["Data engineer", "M2X93", "M1811"], ["Admin", "M2X93", "M1801"]]
    parts = split_by_domain(
        fiches,
        titles,
        fine,
        {"M2X93": 100_000.0},
        {"M2X93": "Experts SI"},
        offers={"date": "2026-11", "counts": {"M1811": 200, "M1801": 800}},
    )
    e = parts["M"]["M1811"]["estimate"]
    assert (e["mid"], e["share"], e["group_offers"], e["date"]) == (20_000, 0.2, 1_000, "2026-11")
