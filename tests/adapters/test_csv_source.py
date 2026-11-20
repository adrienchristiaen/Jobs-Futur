from pathlib import Path

import pytest

from futurmetiers.adapters.csv_source import CsvEmploymentSource, CsvFormatError


def _write(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "panel.csv"
    path.write_text(content, encoding="utf-8")
    return path


def test_loads_long_format(tmp_path: Path) -> None:
    path = _write(tmp_path, "occupation,year,employment\nA,2000,10\nB,2000,30\nA,2001,12.5\n")
    panel = CsvEmploymentSource(path).load()
    assert panel.years() == [2000, 2001]
    assert panel.share("A", 2000) == pytest.approx(0.25)
    assert panel.employment("A", 2001) == pytest.approx(12.5)


def test_extra_columns_are_ignored(tmp_path: Path) -> None:
    path = _write(tmp_path, "occupation,label,year,employment\nA,Data,2000,10\n")
    assert CsvEmploymentSource(path).load().employment("A", 2000) == 10


def test_missing_column_is_reported(tmp_path: Path) -> None:
    path = _write(tmp_path, "occupation,year\nA,2000\n")
    with pytest.raises(CsvFormatError, match="employment"):
        CsvEmploymentSource(path).load()


def test_bad_number_reports_line(tmp_path: Path) -> None:
    path = _write(tmp_path, "occupation,year,employment\nA,2000,10\nB,2000,abc\n")
    with pytest.raises(CsvFormatError, match="ligne 3"):
        CsvEmploymentSource(path).load()


def test_fingerprint_changes_with_content(tmp_path: Path) -> None:
    path = _write(tmp_path, "occupation,year,employment\nA,2000,10\n")
    first = CsvEmploymentSource(path).fingerprint()
    path.write_text("occupation,year,employment\nA,2000,11\n", encoding="utf-8")
    assert CsvEmploymentSource(path).fingerprint() != first
    assert len(first) == 64
