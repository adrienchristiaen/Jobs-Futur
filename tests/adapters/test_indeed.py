from pathlib import Path

from futurmetiers.adapters.indeed import read_indeed, read_mapping


def test_reads_monthly_total_postings(tmp_path: Path) -> None:
    f = tmp_path / "fr.csv"
    f.write_text(
        "date,jobcountry,indeed_job_postings_index,variable,display_name\n"
        "2022-11-01,FR,100,total postings,Legal\n"
        "2022-11-02,FR,110,total postings,Legal\n"
        "2022-11-01,FR,50,new postings,Legal\n",
        encoding="utf-8",
    )
    assert read_indeed(f) == {"Legal": {"2022-11": 105.0}}


def test_reads_mapping_with_empty_rows(tmp_path: Path) -> None:
    f = tmp_path / "m.csv"
    f.write_text(
        'categorie_indeed,familles_fap86,note\n"IT, Ops",M1X M2X,\nManagement,,transversal\n',
        encoding="utf-8",
    )
    assert read_mapping(f) == {"IT, Ops": ["M1X", "M2X"], "Management": []}
