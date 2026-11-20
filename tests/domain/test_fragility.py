from futurmetiers.domain.fragility import fragility


def test_small_families_are_fragile() -> None:
    assert fragility([(2020, 40_000.0), (2024, 41_000.0)]) == [
        "petite famille (moins de 50 000 personnes) : chiffres d'enquête peu précis"
    ]


def test_implausible_jumps_are_fragile() -> None:
    hist = [(2015 + i, 100_000.0) for i in range(9)] + [(2024, 70_000.0)]
    assert any("saut" in r for r in fragility(hist))


def test_steady_large_family_is_fine() -> None:
    assert fragility([(2014 + i, 500_000.0 * 1.02**i) for i in range(11)]) == []


def test_old_jumps_do_not_count() -> None:
    hist = [(2004, 100_000.0), (2005, 140_000.0)] + [(2005 + i, 140_000.0) for i in range(1, 20)]
    assert fragility(hist) == []
