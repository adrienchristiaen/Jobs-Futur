import io
import json
import zipfile
from pathlib import Path

from futurmetiers.sources import Source, file_links, latest_editions, update_sources


def test_latest_editions_keep_detail_files_newest_first() -> None:
    docs = [
        {
            "id": 1,
            "titre": "Individus localisés à la région en 2022",
            "sousTitre": "Fichiers détail",
        },
        {
            "id": 2,
            "titre": "Individus localisés à la région en 2023",
            "sousTitre": "Fichiers détail",
        },
        {"id": 3, "titre": "Individus localisés au canton en 2023", "sousTitre": "Fichiers détail"},
        {"id": 4, "titre": "Individus localisés à la région en 2024", "sousTitre": None},
    ]
    assert latest_editions(docs, r"Individus localisés à la région en (\d{4})") == [
        (2023, 2),
        (2022, 1),
    ]


def test_file_links_filter_on_the_product_page() -> None:
    page = (
        '<a href="/fr/statistiques/fichier/9/RP_indregza.zip">a</a>'
        '<a href="/fr/statistiques/fichier/9/doc.pdf">'
    )
    assert file_links(page, 9, r"\.zip$") == [
        "https://www.insee.fr/fr/statistiques/fichier/9/RP_indregza.zip"
    ]


def _zip(name: str, content: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(f"dossier/{name}", content)
        z.writestr("lisez-moi.txt", "x")
    return buf.getvalue()


def test_update_downloads_unzips_copies_and_keeps_old_on_failure(tmp_path: Path) -> None:
    raw, cache, lock = tmp_path / "raw", tmp_path / "cache", tmp_path / "lock.json"
    cache.mkdir()
    (cache / "dares.xlsx").write_bytes(b"dares")
    (raw).mkdir()
    (raw / "broken.csv").write_text("ancienne version")
    files = {"http://a/data.csv": b"v1", "http://a/arch.zip": _zip("FD_X.csv", "contenu")}

    def fetch(url: str, data: bytes | None = None) -> bytes:
        if url not in files:
            raise OSError("hors ligne")
        return files[url]

    sources = [
        Source("Dares", "Dares", "LO", "dares.xlsx", cached=True),
        Source("Simple", "P", "LO", "data.csv", url="http://a/data.csv"),
        Source("Archive", "P", "LO", "arch", url="http://a/arch.zip", unzip=r"FD_.*\.csv$"),
        Source("En panne", "P", "LO", "broken.csv", url="http://a/broken.csv"),
    ]
    report = {r["name"]: r for r in update_sources(raw, cache, lock, fetch, sources)}
    assert (raw / "dares.xlsx").read_bytes() == b"dares"
    assert (raw / "data.csv").read_bytes() == b"v1"
    assert (raw / "arch" / "FD_X.csv").read_text() == "contenu"
    assert not (raw / "arch" / "lisez-moi.txt").exists()
    assert (raw / "broken.csv").read_text() == "ancienne version"
    assert str(report["En panne"]["status"]).startswith("échec")
    assert report["Simple"]["status"] == "mise à jour"

    again = {r["name"]: r for r in update_sources(raw, cache, lock, fetch, sources)}
    assert again["Simple"]["status"] == "inchangée"
    assert json.loads(lock.read_text())["Simple"]["sha"] == report["Simple"]["sha"]


def test_a_discovered_edition_already_downloaded_is_not_fetched_again(tmp_path: Path) -> None:
    raw, lock = tmp_path / "raw", tmp_path / "lock.json"
    calls: list[str] = []

    def fetch(url: str, data: bytes | None = None) -> bytes:
        calls.append(url)
        return b"gros fichier"

    big = Source(
        "Gros", "Insee", "LO", "big.bin", discover=lambda f: [(2023, ["http://i/2023.bin"])]
    )
    update_sources(raw, tmp_path, lock, fetch, [big])
    report = update_sources(raw, tmp_path, lock, fetch, [big])
    assert calls == ["http://i/2023.bin"]
    assert report[0]["status"] == "inchangée (même édition)"
