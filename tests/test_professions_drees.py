from futurmetiers.professions_drees import _parts, _summary


def test_parts_skip_unknown_and_sum_to_one() -> None:
    by = {
        "exercice": {
            "Libéral": {2026: 80.0},
            "Salarié hospitalier": {2026: 20.0},
            "Non renseigné": {2026: 50.0},
        }
    }
    parts = _parts(by, 2026)
    assert parts == [["libéral", 0.8], ["salarié hospitalier", 0.2]]
    assert _summary(parts).startswith("80 % exercent en libéral")


def test_adeli_labels_count_as_liberal() -> None:
    assert _summary([["libéraux ou mixtes", 0.85], ["autres salariés", 0.15]]).startswith("85 %")
