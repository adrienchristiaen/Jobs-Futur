from pathlib import Path

import pytest

from futurmetiers.cli import build_model, main


def _write_trending_csv(tmp_path: Path) -> Path:
    lines = ["occupation,year,employment"]
    for year in range(1990, 2021):
        t = year - 1990
        lines += [f"A,{year},{100 * 1.05**t}", f"B,{year},{100 * 0.97**t}", f"C,{year},100"]
    path = tmp_path / "panel.csv"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def test_build_model_names() -> None:
    assert build_model("naive").name == "naive"
    assert build_model("trend7").name == "trend7"
    assert build_model("damped5").name == "damped5"
    assert build_model("combo").name == "combo(naive+trend5)"
    with pytest.raises(ValueError):
        build_model("magic")


def test_exploratory_run_prints_report_and_warning(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(
        [
            "backtest",
            "--data",
            str(_write_trending_csv(tmp_path)),
            "--origins",
            "2005,2010",
            "--horizon",
            "10",
            "--candidate",
            "trend5",
        ]
    )
    out = capsys.readouterr().out
    assert "EXPLORATOIRE" in out
    assert "naive" in out and "trend5+band80" in out
    assert "sha256" in out
    assert code in (0, 1)


def test_holdout_refused_outside_preregistered_commit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(
        [
            "backtest",
            "--data",
            str(_write_trending_csv(tmp_path)),
            "--origins",
            "2010",
            "--horizon",
            "10",
            "--candidate",
            "trend5",
            "--holdout",
            "--repo",
            str(tmp_path),
        ]
    )
    assert code == 2
    assert "pré-enregistr" in capsys.readouterr().err


def test_convert_dares_writes_engine_csv(tmp_path: Path) -> None:
    import openpyxl

    from futurmetiers.adapters.csv_source import CsvEmploymentSource

    xlsx = tmp_path / "dares.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.append(("Année", "Code FAP", "Libellé", "Effectif"))
    for y in (2004, 2005):
        ws.append((y, "ENS", "ENS", 100.0))
        ws.append((y, "A0X", "Agriculteurs", 40.0))
        ws.append((y, "B0X", "BTP", 60.0))
    wb.save(xlsx)
    out = tmp_path / "panel.csv"
    assert main(["convert-dares", "--xlsx", str(xlsx), "--level", "fap86", "--out", str(out)]) == 0
    panel = CsvEmploymentSource(out).load()
    assert panel.share("A0X", 2005) == pytest.approx(0.4)


def test_backtest_accepts_data_lag(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    main(
        [
            "backtest",
            "--data",
            str(_write_trending_csv(tmp_path)),
            "--origins",
            "2010",
            "--horizon",
            "5",
            "--candidate",
            "trend5",
            "--data-lag",
            "1",
        ]
    )
    out = capsys.readouterr().out
    assert "délai d'information : 1 an" in out
    assert "2009 → 2015" in out
