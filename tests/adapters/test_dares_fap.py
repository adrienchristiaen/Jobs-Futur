from pathlib import Path

import openpyxl
import pytest

from futurmetiers.adapters.dares_fap import (
    DaresFormatError,
    extract_level,
    read_dares_xlsx,
)

HEADER = ("Année", "Code FAP", "Libellé", "Effectif")


def _rows(years: tuple[int, ...] = (2004, 2005)) -> list[tuple[object, ...]]:
    rows: list[tuple[object, ...]] = []
    for y in years:
        rows += [
            (float(y), "ENS", "ENS", 300.0),
            (float(y), "A", "Agriculture", 100.0),
            (float(y), "A0X", "Agriculteurs", 60.0),
            (float(y), "A1X", "Maraîchers", 40.0),
            (float(y), "A0X40", "Agriculteurs détail", 60.0),
            (float(y), "B", "BTP", 200.0),
            (float(y), "B0X", "Ouvriers BTP", 200.0),
        ]
    return rows


def test_extracts_fap86_without_total_or_other_levels() -> None:
    records = extract_level(_rows(), "fap86")
    assert sorted({code for code, _, _ in records}) == ["A0X", "A1X", "B0X"]
    assert ("A0X", 2004, 60.0) in records


def test_extracts_fap22() -> None:
    codes = {code for code, _, _ in extract_level(_rows(), "fap22")}
    assert codes == {"A", "B"}


def test_rejects_unknown_level() -> None:
    with pytest.raises(ValueError):
        extract_level(_rows(), "fap999")


def test_sum_must_match_total() -> None:
    rows = [*_rows(), (2004.0, "C0X", "Fantôme", 5000.0)]
    with pytest.raises(DaresFormatError, match="2004"):
        extract_level(rows, "fap86")


def test_family_missing_in_one_year_is_rejected() -> None:
    rows = [r for r in _rows() if not (r[0] == 2005.0 and r[1] == "A1X")]
    rows = [(2005.0, "ENS", "ENS", 260.0) if r[:2] == (2005.0, "ENS") else r for r in rows]
    with pytest.raises(DaresFormatError, match="A1X"):
        extract_level(rows, "fap86")


def test_missing_total_is_rejected() -> None:
    rows = [r for r in _rows() if r[1] != "ENS"]
    with pytest.raises(DaresFormatError, match="ENS"):
        extract_level(rows, "fap86")


def test_reads_real_xlsx_layout(tmp_path: Path) -> None:
    path = tmp_path / "dares.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.append(HEADER)
    for row in _rows():
        ws.append(row)
    wb.save(path)
    rows = read_dares_xlsx(path)
    assert len(rows) == len(_rows())
    assert rows[0][1] == "ENS"


def test_rejects_unexpected_header(tmp_path: Path) -> None:
    path = tmp_path / "bad.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.append(("Year", "Code", "Label", "Value"))
    wb.save(path)
    with pytest.raises(DaresFormatError, match="en-tête"):
        read_dares_xlsx(path)


def test_banking_codes_with_two_letters_are_included() -> None:
    """Les codes Q (« QAX », « QAX01 ») ont une lettre en 2e position : réel cas Dares."""
    rows = [
        (2004.0, "ENS", "ENS", 100.0),
        (2004.0, "Q", "Banque", 100.0),
        (2004.0, "QAX", "Experts finance", 100.0),
        (2004.0, "QAX01", "Experts de la finance", 100.0),
    ]
    assert extract_level(rows, "fap86") == [("QAX", 2004, 100.0)]
    assert extract_level(rows, "fap228") == [("QAX01", 2004, 100.0)]
