from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.professions import REST, split_panel


def fine() -> EmploymentPanel:
    return EmploymentPanel({y: {"L5X91": 200.0, "L5X92": 100.0} for y in (2019, 2020, 2021)})


def test_split_replaces_subfamily_by_profession_and_rest() -> None:
    out = split_panel(fine(), {"L5X91": {"avocats": {2020: 80.0, 2021: 90.0, 2022: 95.0}}})
    assert out is not None
    panel, kept = out
    assert panel.years() == [2020, 2021]  # années communes seulement
    assert panel.employment("L5X91~avocats", 2021) == 90.0
    assert panel.employment(f"L5X91~{REST}", 2021) == 110.0
    assert panel.employment("L5X92", 2020) == 100.0
    assert kept == ["L5X91~avocats"]


def test_profession_bigger_than_subfamily_is_dropped() -> None:
    _, kept = split_panel(fine(), {"L5X91": {"avocats": {2020: 250.0, 2021: 90.0}}})
    assert kept == []
