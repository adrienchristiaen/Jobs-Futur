from pathlib import Path

from futurmetiers.census_history import (
    aggregate_prof,
    edition_year,
    nomenclature,
    zone_links,
)


def test_zone_archives_prefer_text_over_dbase() -> None:
    page = (
        '<a href="/fr/statistiques/fichier/2409379/rp2013_indreg_txt.zip">'
        '<a href="/fr/statistiques/fichier/2409379/rp2013_indregza_dbase.zip">'
        '<a href="/fr/statistiques/fichier/2409379/rp2013_indregza_txt.zip">'
        '<a href="/fr/statistiques/fichier/2409379/rp2013_indregzb_txt.zip">'
    )
    assert [u.rsplit("/", 1)[1] for u in zone_links(page, 2409379)] == [
        "rp2013_indregza_txt.zip",
        "rp2013_indregzb_txt.zip",
    ]
    mid = (
        '<a href="/fr/statistiques/fichier/5395740/RP2018_indregza_dbf.zip">'
        '<a href="/fr/statistiques/fichier/5395740/RP2018_indregza_csv.zip">'
    )
    assert [u.rsplit("/", 1)[1] for u in zone_links(mid, 5395740)] == ["RP2018_indregza_csv.zip"]
    recent = '<a href="/fr/statistiques/fichier/9004831/RP2023_indregza.zip">'
    assert zone_links(recent, 9004831)[0].endswith("RP2023_indregza.zip")


def test_edition_year_from_either_title_style() -> None:
    assert edition_year({"titre": "Individus localisés à la région en 2018"}) == 2018
    assert (
        edition_year(
            {
                "titre": "Fichiers Individus localisés à la région",
                "sousTitre": "Recensement de la population 2012 - Fichiers détail",
            }
        )
        == 2012
    )
    assert edition_year({"titre": "Documentation fichier détail : Individus"}) is None


def test_nomenclature_is_detected_from_the_codes() -> None:
    assert nomenclature(["388a", "231a", "ZZZZ"]) == "PCS2003"
    assert nomenclature(["38G2", "23A1", "ZZZZ"]) == "PCS2020"


def test_people_per_profession_are_summed_with_weights(tmp_path: Path) -> None:
    f = tmp_path / "x.txt"
    f.write_text("REGION;prof;IPONDI;AGED\n11;388a;2.5;30\n11;388a;1,5;31\n24;231a;3;40\n")
    assert aggregate_prof(f) == {"388a": 4.0, "231a": 3.0}


def test_a_failing_year_does_not_stop_the_others(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import futurmetiers.census_history as ch

    monkeypatch.setattr(ch, "discover", lambda fetch: {2015: ["a"], 2016: ["b"]})

    def counts(links: list[str]) -> dict[str, float]:
        if links == ["a"]:
            raise OSError("archive abîmée")
        return {"388a": 1.0}

    monkeypatch.setattr(ch, "year_counts", counts)
    assert ch.update(tmp_path) == [2016]
    assert not (tmp_path / "2015.json").exists()


def test_discovery_tries_other_wordings_until_the_year_is_found() -> None:
    import json

    from futurmetiers.census_history import discover

    asked: list[str] = []

    def fetch(url: str, data: bytes | None = None) -> bytes:
        if data is None:  # page produit
            return b'<a href="/fr/statistiques/fichier/77/RP2018_indregza.zip">'
        q = json.loads(data)["q"]
        asked.append(q)
        hit = "recensement 2018" in q
        doc = {
            "titre": "Individus localisés à la région en 2018",
            "id": 77,
            "sousTitre": "Recensement de la population - Fichiers détail",
        }
        return json.dumps({"documents": [doc] if hit else []}).encode()

    found = discover(fetch, first=2018, last=2018)
    assert list(found) == [2018]
    assert len(asked) >= 2
