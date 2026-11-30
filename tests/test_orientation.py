from pathlib import Path

from futurmetiers.orientation_build import orientation_data


def _csv(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def test_each_job_gets_its_interest_profile_and_the_facts_used_for_priorities(
    tmp_path: Path,
) -> None:
    _csv(
        tmp_path / "unix_referentiel_code_rome_riasec_v462_utf8.csv",
        '"code_rome","riasec_majeur","riasec_mineur"\n"M1811","I","C"\n"A1501","R",""\n',
    )
    _csv(
        tmp_path / "unix_centre_interet_v462_utf8.csv",
        '"code_centre_interet","libelle_centre_interet","definition_centre_interet"\n'
        '"15","J\'aime manier les chiffres","x"\n"29","J\'aime les nouvelles technologies","y"\n',
    )
    _csv(
        tmp_path / "unix_arborescence_centre_interet_v462_utf8.csv",
        '"code_centre_interet","libelle_centre_interet","code_ogr_rome","code_rome","libelle_rome","principal"\n'
        '"15","x","1","M1811","Data engineer","non"\n"29","x","1","M1811","Data engineer","oui"\n',
    )
    parts = {
        "M": {
            "M1811": {
                "label": "Data engineer",
                "sub": "M2X93",
                "cadre": True,
                "quality": {"salary": 3200, "cdi": 0.8, "saturday": 0.2},
                "estimate": {"mid": 19_800},
                "group": {"code": "M2X93"},
            }
        },
        "A": {"A1501": {"label": "Soigneur", "sub": "A0Z43", "cadre": False}},
    }
    out = orientation_data(tmp_path, parts)
    assert out["interests"] == [
        [15, "J'aime manier les chiffres"],
        [29, "J'aime les nouvelles technologies"],
    ]
    soigneur = ["A1501", "Soigneur", "A0Z43", "R", "", [], 0, None, None, None, None, None]
    assert out["jobs"][0] == soigneur
    assert out["jobs"][1] == [
        "M1811",
        "Data engineer",
        "M2X93",
        "I",
        "C",
        [15, 29],
        1,
        3200,
        0.8,
        0.2,
        19_800,
        "M2X93",
    ]
