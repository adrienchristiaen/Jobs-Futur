from pathlib import Path

import openpyxl

from futurmetiers.adapters.drees import read_drees_national


def make(path: Path, sheet: str = "Effectifs") -> Path:
    wb = openpyxl.Workbook()
    wb.active.title = "Lisez-moi"
    ws = wb.create_sheet(sheet)
    ws.append(["territoire", "region", "exercice", "sexe", "effectif_2023", "effectif_2024"])
    ws.append(["0-France entière", "00-Ensemble", "0-Ensemble", "0-Ensemble", 100, 110])
    ws.append(["0-France entière", "00-Ensemble", "0-Ensemble", "1-Hommes", 40, 44])
    ws.append(["0-France entière", "00-Ensemble", "1-Libéral", "0-Ensemble", 70, 80])
    ws.append(["0-France entière", "00-Ensemble", "3-Salarié hospitalier", "0-Ensemble", 30, "ND"])
    ws.append(["1-Région", "11-Île-de-France", "0-Ensemble", "0-Ensemble", 20, 22])
    out = path / "x.xlsx"
    wb.save(out)
    return out


def test_national_total_and_breakdown_by_exercise(tmp_path: Path) -> None:
    d = read_drees_national(make(tmp_path))
    assert d["total"] == {2023: 100.0, 2024: 110.0}
    assert d["by"]["exercice"] == {
        "Libéral": {2023: 70.0, 2024: 80.0},
        "Salarié hospitalier": {2023: 30.0},
    }


def test_singular_sheet_name_is_accepted(tmp_path: Path) -> None:
    assert read_drees_national(make(tmp_path, "Effectif"))["total"][2024] == 110.0
