import pytest

from futurmetiers.domain.exposure import family_exposure

# Deux métiers Insee (PCS) : « P1 » (1000 personnes), « P2 » (3000 personnes).
N = {"P1": 1000.0, "P2": 3000.0}
# P1 va entièrement dans la famille F ; P2 se partage entre F (1/3) et G (2/3).
FAP = {"P1": {"F": 1.0}, "P2": {"F": 1 / 3, "G": 2 / 3}}
# P1 correspond à la profession internationale 4110 (exposée, niveau 4) ;
# P2 à 9112 (non exposée, absente de la liste de l'OIT).
ISCO = {"P1": {"4110": 1.0}, "P2": {"9112": 1.0}}
GRADIENTS = {"4110": 4}


def test_index_is_employment_weighted_gradient() -> None:
    exp = family_exposure(N, FAP, ISCO, GRADIENTS)
    # F = 1000 personnes exposées niveau 4 + 1000 non exposées : indice (4/4 * 1000) / 2000
    assert exp["F"].index == pytest.approx(0.5)
    assert exp["F"].share_high == pytest.approx(0.5)
    assert exp["F"].people == pytest.approx(2000)
    assert exp["G"].index == 0.0


def test_moderate_gradients_count_as_exposed_but_not_high() -> None:
    exp = family_exposure(N, FAP, ISCO, {"4110": 2})
    assert exp["F"].share_exposed == pytest.approx(0.5)
    assert exp["F"].share_high == 0.0
    assert exp["F"].index == pytest.approx(0.25)


def test_profession_without_count_is_reported_not_guessed() -> None:
    exp = family_exposure({"P1": 1000.0}, FAP, ISCO, GRADIENTS)
    assert "P2" in exp["F"].missing_professions
    assert exp["F"].people == pytest.approx(1000)


def test_probabilities_must_sum_to_one() -> None:
    with pytest.raises(ValueError, match="P2"):
        family_exposure(N, {"P1": {"F": 1.0}, "P2": {"F": 0.5}}, ISCO, GRADIENTS)


# --- conversion d'un indicateur d'une nomenclature vers une autre ----------------------

from futurmetiers.domain.exposure import convert_values  # noqa: E402


def test_convert_values_is_a_weighted_average() -> None:
    values = {"OLD1": 0.10, "OLD2": -0.20}
    split = {"OLD1": {"NEW": 1.0}, "OLD2": {"NEW": 0.5, "OTHER": 0.5}}
    weights = {"OLD1": 100.0, "OLD2": 200.0}
    out = convert_values(values, split, weights)
    # NEW reçoit 100 personnes de OLD1 et 100 de OLD2 : moyenne (0.10 - 0.20) / 2
    assert out["NEW"] == pytest.approx(-0.05)
    assert out["OTHER"] == pytest.approx(-0.20)


def test_convert_values_ignores_old_codes_without_value() -> None:
    out = convert_values(
        {"OLD1": 0.1}, {"OLD1": {"NEW": 1.0}, "OLD2": {"NEW": 1.0}}, {"OLD1": 1.0, "OLD2": 1.0}
    )
    assert out["NEW"] == pytest.approx(0.1)
