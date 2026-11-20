# ruff: noqa: E501
from pathlib import Path

import pytest

from futurmetiers.adapters.exposure_sources import (
    SourceFormatError,
    parse_ilo_gradients,
    read_insee_pcs_isco,
    split_from_rows,
)

ILO_TEXT = """
     Exposure       4-digit code   Occupation Name                                                 Mean   SD

     Gradient 4     4132           Data Entry Clerks                                               0.7    0.03

                                   Software and Applications Developers and Analysts Not
     Gradient 3     2519           Elsewhere Classified                                            0.55   0.16
49    ILO Working Paper 140
     Gradient 1     8322           Car, Taxi and Van Drivers                                       0.28   0.23
"""


def test_ilo_rows_including_wrapped_names() -> None:
    g = parse_ilo_gradients(ILO_TEXT, expected=3)
    assert g == {"4132": 4, "2519": 3, "8322": 1}


def test_ilo_row_count_is_checked() -> None:
    with pytest.raises(SourceFormatError, match="112"):
        parse_ilo_gradients(ILO_TEXT, expected=112)


def test_insee_matrix_drops_non_significant_and_renormalises(tmp_path: Path) -> None:
    path = tmp_path / "m.csv"
    path.write_text(
        "PCS4;ISCO4;PCT;croisement_pr\n"
        "10A1;6111;90;x\n10A1;1311;ns;x\n10A1;6112;5;x\n"
        "10A2;6113;100;x\n",
        encoding="utf-8",
    )
    m = read_insee_pcs_isco(path)
    assert m["10A1"] == pytest.approx({"6111": 90 / 95, "6112": 5 / 95})
    assert m["10A2"] == {"6113": 1.0}


def test_split_from_rows_groups_and_renormalises() -> None:
    rows = [("A", "x", 0.75), ("A", "y", 0.249), ("B", "x", 1.0)]
    s = split_from_rows(rows)
    assert s["A"]["x"] == pytest.approx(0.75 / 0.999)
    assert sum(s["A"].values()) == pytest.approx(1.0)
