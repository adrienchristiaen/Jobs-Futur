from futurmetiers.domain.baselines import NaiveShareModel
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.subfamilies_build import subfamily_rows


def test_rows_only_for_families_with_several_subfamilies() -> None:
    p = EmploymentPanel(
        {y: {"A0X01": 100_000, "A0X02": 300_000, "B1X01": 600_000} for y in range(2015, 2025)}
    )
    labels = {"A0X01": "Un", "A0X02": "Deux", "B1X01": "Seul"}
    rows = subfamily_rows(p, labels, NaiveShareModel(), 2)
    assert list(rows) == ["A0X"]
    first, second = rows["A0X"]
    assert (first["code"], first["label"]) == ("A0X02", "Deux")  # le plus gros d'abord
    assert first["history"][-1] == [2024, 300_000]
    assert first["outlook"][0][:2] == [2025, 300_000]
    assert second["fragile"] == []
