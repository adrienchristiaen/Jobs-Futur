from futurmetiers.adapters.dares_portraits import quality_from_rows, series_from_rows


def test_group_series_by_fap_code() -> None:
    rows = [[2004.0, "M2X93", "Experts SI", 49000.0], [2024.0, "M2X93", "Experts SI", 216300.0]]
    assert series_from_rows(rows) == {"M2X93": {2004: 49000.0, 2024: 216300.0}}


def test_quality_indicators_for_the_latest_period_with_all_jobs_reference() -> None:
    wish = [
        ["M2X93", "x", "Ne souhaite pas changer", "2023-2025", 0.856, 186800.0],
        ["M2X93", "x", "Augmenter ses revenus", "2023-2025", 0.144, 31400.0],
        ["A", "x", "Ne souhaite pas changer", "2023-2025", 0.7, 700.0],
        ["A", "x", "Autre", "2023-2025", 0.3, 300.0],
    ]
    status = [
        ["M2X93", "x", "CDI", "2023-2025", 0.797, 1.0],
        ["M2X93", "x", "CDD", "2023-2025", 0.022, 1.0],
        ["M2X93", "x", "Intérimaires", "2023-2025", 0.01, 1.0],
        ["M2X93", "x", "CDI", "2003-2005", 0.5, 1.0],
    ]
    hours = [["M2X93", "x", "Travail le samedi", "2023-2025", 0.22, 1.0]]
    salary = [["M2X93", "x", "2023-2025", 3200.0]]
    q = quality_from_rows(wish=wish, status=status, hours=hours, salary=salary)
    assert q["period"] == "2023-2025"
    assert q["groups"]["M2X93"] == {
        "stay": 0.856,
        "cdi": 0.797,
        "short": 0.032,
        "saturday": 0.22,
        "salary": 3200,
    }
    assert q["all"]["stay"] == 0.7  # moyenne de tous les métiers (grands domaines, pondérée)


def test_reference_uses_each_domain_total_employment() -> None:
    from futurmetiers.adapters.dares_portraits import quality_from_rows

    # domaine A : 1 000 emplois, 20 % le samedi ; domaine B : 3 000 emplois, 60 % le samedi
    hours = [
        ["A", "x", "Travail le samedi", "2023-2025", 0.2, 200.0],
        ["A", "x", "Travail de nuit", "2023-2025", 0.1, 100.0],
        ["B", "x", "Travail le samedi", "2023-2025", 0.6, 1800.0],
    ]
    wish = [["A", "x", "Ne souhaite pas changer", "2023-2025", 1.0, 1000.0]]
    q = quality_from_rows(wish=wish, status=[], hours=hours, salary=[])
    assert q["all"]["saturday"] == 0.5  # 2 000 / 4 000
