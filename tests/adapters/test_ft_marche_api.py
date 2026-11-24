from futurmetiers.adapters.ft_marche import series_from_response


def test_quarterly_series_kept_for_chosen_nomenclatures() -> None:
    resp = {
        "listeValeursParPeriode": [
            {"codeNomenclature": "TOFF", "codePeriode": "2021T1", "valeurPrincipaleNombre": 1160},
            {"codeNomenclature": "PE", "codePeriode": "2021T1", "valeurPrincipaleNombre": 80},
            {"codeNomenclature": "TOFF", "codePeriode": "2021T2", "valeurPrincipaleNombre": 1230},
        ]
    }
    assert series_from_response(resp, ("TOFF",)) == {"TOFF": {"2021T1": 1160, "2021T2": 1230}}


def test_empty_answer_gives_empty_series() -> None:
    assert series_from_response({}, ("ABC",)) == {"ABC": {}}


def test_refresh_only_when_the_producer_publishes_a_new_release() -> None:
    from futurmetiers.adapters.ft_marche import needs_refresh

    assert needs_refresh(None, "2026-09-23T11:04:21")
    assert needs_refresh("2026-06-20T10:00:00", "2026-09-23T11:04:21")
    assert not needs_refresh("2026-09-23T11:04:21", "2026-09-23T11:04:21")
