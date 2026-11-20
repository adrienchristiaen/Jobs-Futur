import json
from pathlib import Path

from futurmetiers.adapters.extras_sources import (
    ese_split,
    read_gpts,
    read_pcs2003_pcs2020,
    region_paths,
    soc_to_isco,
)


def test_gpts_scores_are_averaged_per_six_digit_soc(tmp_path: Path) -> None:
    f = tmp_path / "g.csv"
    f.write_text(
        "O*NET-SOC Code,Title,dv_rating_beta\n"
        "11-1011.00,Chief,0.2\n11-1011.03,Chief bis,0.4\n15-1252.00,Dev,0.9\n",
        encoding="utf-8",
    )
    scores = read_gpts(f)
    assert round(scores["11-1011"], 6) == 0.3 and scores["15-1252"] == 0.9


def test_soc_scores_are_averaged_per_isco() -> None:
    out = soc_to_isco({"a": 1.0, "b": 3.0, "c": 5.0}, {"a": ["1111"], "b": ["1111", "2222"]})
    assert out == {"1111": 2.0, "2222": 3.0}


def test_pcs2003_matrix_drops_non_significant_cells(tmp_path: Path) -> None:
    f = tmp_path / "m.csv"
    f.write_text(
        '"PCS2003";"PCS2020";"pct"\n"111a";"10A1";"90"\n"111a";"23B2";"ns"\n"111a";"23A1";"10"\n',
        encoding="utf-8",
    )
    assert read_pcs2003_pcs2020(f) == {"111a": {"10A1": 0.9, "23A1": 0.1}}


def test_employer_only_codes_borrow_their_siblings() -> None:
    p2003 = {"543a": {"X": 1.0}, "543b": {"Y": 1.0}}
    assert ese_split(["543a", "543g", "999z"], p2003) == {
        "543a": {"X": 1.0},
        "543g": {"X": 0.5, "Y": 0.5},
    }


def test_region_paths_draw_one_path_per_region(tmp_path: Path) -> None:
    square = [[[0, 45], [1, 45], [1, 46], [0, 46], [0, 45]]]
    geo = {
        "features": [
            {
                "properties": {"code": "11", "nom": "A"},
                "geometry": {"type": "Polygon", "coordinates": square},
            }
        ]
    }
    f = tmp_path / "r.geojson"
    f.write_text(json.dumps(geo), encoding="utf-8")
    out = region_paths(f, width=100)
    assert out["regions"][0]["code"] == "11" and out["regions"][0]["d"].startswith("M")
    assert out["width"] == 100
