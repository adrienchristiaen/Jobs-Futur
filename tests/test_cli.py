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
