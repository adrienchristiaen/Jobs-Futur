import pytest

from futurmetiers.domain.pathways import family_links, rank_pathways

# Fiches ROME : R1, R2 dans la famille F ; R3 dans G ; R4 partagée G/H.
ROME_FAP = {"R1": {"F": 1.0}, "R2": {"F": 1.0}, "R3": {"G": 1.0}, "R4": {"G": 0.5, "H": 0.5}}
MOBILITY = [("R1", "R3"), ("R2", "R3"), ("R2", "R4"), ("R1", "R2"), ("R3", "R1")]


def test_links_aggregate_rome_mobilities_into_families() -> None:
    links = family_links(MOBILITY, ROME_FAP)
    # F a 2 fiches ; vers G : R1→R3 (1) + R2→R3 (1) + R2→R4 (0,5) = 2,5 ; vers H : 0,5
    assert links["F"]["G"] == pytest.approx(2.5 / 2)
    assert links["F"]["H"] == pytest.approx(0.5 / 2)
    assert "F" not in links["F"]  # pas de lien d'une famille vers elle-même


def test_unknown_rome_codes_are_ignored() -> None:
    links = family_links([("R1", "ZZZZ")], ROME_FAP)
    assert links.get("F", {}) == {}


def test_rank_prefers_strong_links_and_flags_lower_exposure() -> None:
    links = {"F": {"G": 1.25, "H": 0.25, "K": 0.05}}
    exposure = {"F": 0.6, "G": 0.2, "H": 0.7, "K": 0.0}
    ranked = rank_pathways(links, exposure, "F", limit=2, min_strength=0.1)
    assert [p.code for p in ranked] == ["G", "H"]
    assert ranked[0].less_exposed is True
    assert ranked[1].less_exposed is False


def test_tiny_exposure_differences_do_not_count_as_less_exposed() -> None:
    links = {"F": {"G": 1.0}}
    ranked = rank_pathways(links, {"F": 0.75, "G": 0.74}, "F")
    assert ranked[0].less_exposed is False
