import json

import pytest

from futurmetiers.adapters.dares_fap import extract_age_shares, extract_labels
from futurmetiers.adapters.site_export import FamilyInfo, build_payload
from futurmetiers.domain.outlook import OutlookPoint
from futurmetiers.domain.panel import EmploymentPanel

ROWS = [
    (2004.0, "ENS", "ENS", 100.0),
    (2004.0, "M", "Informatique", 100.0),
    (2004.0, "M2X", "Ingénieurs de l'informatique", 100.0),
    (2004.0, "M2X01", "Ingénieurs et cadres d'étude en informatique", 60.0),
    (2004.0, "M2X01a", "Développeurs", 30.0),
]


def test_labels_cover_all_levels() -> None:
    labels = extract_labels(ROWS)
    assert labels["M2X"] == "Ingénieurs de l'informatique"
    assert labels["M2X01a"] == "Développeurs"
    assert "ENS" not in labels


def test_age_shares_for_one_period() -> None:
    rows = [
        ("M2X", "Ingé", "55 ans et plus", "2023-2025", 0.132, 1.0),
        ("M2X", "Ingé", "Moins de 30 ans", "2023-2025", 0.186, 1.0),
        ("M2X", "Ingé", "55 ans et plus", "2003-2005", 0.08, 1.0),
    ]
    shares = extract_age_shares(rows, "2023-2025")
    assert shares["M2X"] == {"55 ans et plus": 0.132, "Moins de 30 ans": 0.186}


def _payload() -> dict[str, object]:
    panel = EmploymentPanel.from_records(
        [("M2X", 2023, 80.0), ("M2X", 2024, 90.0), ("B0X", 2024, 10.0), ("B0X", 2023, 20.0)]
    )
    outlook = {
        "M2X": [OutlookPoint(2025, 0.92, 0.9, 0.95)],
        "B0X": [OutlookPoint(2025, 0.08, 0.05, 0.1)],
    }
    families = {
        "M2X": FamilyInfo("Ingénieurs de l'informatique", "M", ("Développeurs",), 0.132, 0.186),
        "B0X": FamilyInfo("Ouvriers du BTP", "B", (), None, None),
    }
    return build_payload(
        panel=panel,
        outlook=outlook,
        families=families,
        domains={"M": "Informatique", "B": "Bâtiment"},
        validation=[{"test": "x", "verdict": "GO"}],
        meta={"generated": "2026-11-20"},
    )


def test_payload_converts_shares_to_people_at_constant_total() -> None:
    fam = {f["code"]: f for f in _payload()["families"]}  # type: ignore[union-attr,index]
    assert fam["M2X"]["history"] == [[2023, 80.0], [2024, 90.0]]
    assert fam["M2X"]["outlook"] == [[2025, 92.0, 90.0, 95.0]]
    assert fam["M2X"]["keywords"] == ["Développeurs"]
    assert fam["B0X"]["senior_share"] is None


def test_payload_is_json_and_sorted_by_size() -> None:
    payload = _payload()
    assert [f["code"] for f in payload["families"]] == ["M2X", "B0X"]  # type: ignore[union-attr,index]
    json.dumps(payload)


def test_family_without_outlook_is_an_error() -> None:
    panel = EmploymentPanel.from_records([("M2X", 2024, 90.0)])
    with pytest.raises(ValueError, match="M2X"):
        build_payload(panel, {}, {"M2X": FamilyInfo("x", "M", (), None, None)}, {}, [], {})
