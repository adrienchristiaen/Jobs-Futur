import pytest

from futurmetiers.adapters.census import NON_MARKET_NA88, aggregate_census


def test_counts_and_non_market_share_per_profession() -> None:
    rows = [
        ("54A2", "84", 10.0),  # secrétaire dans l'administration publique
        ("54A2", "70", 30.0),  # secrétaire dans une entreprise
        ("31A1", "86", 5.0),
        ("ZZZZ", "ZZ", 99.0),  # pas en emploi : ignoré
    ]
    counts, public = aggregate_census(rows)
    assert counts == {"54A2": 40.0, "31A1": 5.0}
    assert public["54A2"] == pytest.approx(0.25)
    assert public["31A1"] == 1.0


def test_non_market_sectors_are_the_insee_oq_group() -> None:
    assert {"84", "85", "86", "87", "88"} == NON_MARKET_NA88
