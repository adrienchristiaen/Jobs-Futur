"""Effectifs par profession détaillée, recensement après recensement (Insee, fichiers détail
« Individus localisés à la région »). On garde seulement les totaux par profession : quelques Ko
par année dans data/cache/census_prof, au lieu de plusieurs Go de fichiers bruts.

Découverte automatique : chaque année est cherchée dans le catalogue de l'Insee sous ses deux
styles de titre connus ; une nouvelle édition est traitée dès sa parution, les anciennes jamais
deux fois."""

from __future__ import annotations

import json
import re
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from futurmetiers.sources import INSEE, Fetch, http_get, insee_search

FIRST_YEAR = 2006
TITLE = re.compile(r"Individus localisés à la région en (\d{4})")
OLD_TITLE = re.compile(r"Fichiers Individus localisés à la région")


def edition_year(doc: dict[str, Any]) -> int | None:
    title = str(doc.get("titre", "")).strip()
    if m := TITLE.fullmatch(title):
        return int(m.group(1))
    if OLD_TITLE.fullmatch(title) and (m := re.search(r"(\d{4})", str(doc.get("sousTitre")))):
        return int(m.group(1))
    return None


def zone_links(page: str, product: int) -> list[str]:
    """Une archive par zone ; version texte plutôt que dBase quand les deux existent."""
    links = set(re.findall(rf"/fr/statistiques/fichier/{product}/[^\"'\s<>]+\.zip", page))
    zones: dict[str, str] = {}
    for link in sorted(links):
        m = re.search(r"(?i)indregz([a-z])(_[a-z]+)?\.zip$", link)
        if m and (m.group(2) or "").lower() not in ("_dbase", "_dbf"):
            zones[m.group(1).lower()] = INSEE + link
    return [zones[z] for z in sorted(zones)]


QUERIES = (  # le moteur de l'Insee classe différemment selon la formulation
    "Individus localisés à la région en {y}",
    "Individus localisés à la région en {y} fichier détail recensement",
    "recensement {y} individus région fichier détail",
)


def discover(
    fetch: Fetch = http_get, first: int = FIRST_YEAR, last: int | None = None
) -> dict[int, list[str]]:
    import datetime as dt

    last = last or dt.date.today().year
    products: dict[int, int] = {}
    for year in range(first, last + 1):
        for query in QUERIES:
            for doc in insee_search(query.format(y=year), fetch):
                found = edition_year(doc)
                if found and "ichier" in str(doc.get("sousTitre") or ""):
                    products.setdefault(found, int(str(doc["id"])))
            if year in products:
                break
    out = {}
    for year, product in sorted(products.items()):
        page = fetch(f"{INSEE}/fr/statistiques/{product}").decode("utf-8", "replace")
        if links := zone_links(page, product):
            out[year] = links
    return out


def nomenclature(codes: list[str]) -> str:
    old = sum(bool(re.fullmatch(r"\d{3}[a-z]", c)) for c in codes)
    new = sum(bool(re.fullmatch(r"\d{2}[A-Z]\d", c)) for c in codes)
    return "PCS2003" if old >= new else "PCS2020"


def aggregate_prof(path: Path) -> dict[str, float]:
    """Somme des poids (IPONDI) par profession (PROF), quel que soit le séparateur, la casse
    des noms de colonnes ou la virgule décimale."""
    import duckdb

    con = duckdb.connect()
    con.execute("SET enable_progress_bar = false")
    cols = [
        c[0]
        for c in con.sql(f"DESCRIBE SELECT * FROM read_csv('{path}', all_varchar=true)").fetchall()
    ]
    prof = next(c for c in cols if c.upper() == "PROF")
    weight = next(c for c in cols if c.upper() == "IPONDI")
    rows = con.sql(
        f"SELECT \"{prof}\", SUM(CAST(REPLACE(\"{weight}\", ',', '.') AS DOUBLE)) "
        f"FROM read_csv('{path}', all_varchar=true) GROUP BY 1"
    ).fetchall()
    return {str(p): float(w) for p, w in rows if p}


def _download(url: str, dest: Path, tries: int = 3) -> None:
    """Téléchargement vérifié : l'archive doit s'ouvrir, sinon on réessaie."""
    import shutil
    import time
    import urllib.request

    req = urllib.request.Request(url, headers={"User-Agent": "futur-metiers (open data)"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=600) as r, dest.open("wb") as out:
                shutil.copyfileobj(r, out, 1 << 20)
            if zipfile.is_zipfile(dest):
                return
        except OSError:
            pass
        time.sleep(10 * (attempt + 1))
    raise OSError(f"archive illisible après {tries} essais : {url}")


def year_counts(links: list[str]) -> dict[str, float]:
    """Télécharge, agrège puis efface chaque zone l'une après l'autre (disque limité)."""
    total: dict[str, float] = {}
    with tempfile.TemporaryDirectory() as tmp:
        for url in links:
            archive = Path(tmp) / "zone.zip"
            _download(url, archive)
            with zipfile.ZipFile(archive) as z:
                name = max(
                    (n for n in z.namelist() if re.search(r"(?i)\.(csv|txt)$", n)),
                    key=lambda n: z.getinfo(n).file_size,
                )
                data = Path(z.extract(name, tmp))
            archive.unlink()
            for prof, w in aggregate_prof(data).items():
                total[prof] = total.get(prof, 0.0) + w
            data.unlink()
    return total


def update(cache: Path, fetch: Fetch = http_get, workers: int = 4) -> list[int]:
    """Traite les éditions absentes du cache, plusieurs à la fois ; renvoie les années ajoutées.
    Chaque année est écrite dès qu'elle est prête : une coupure ne fait perdre que l'année en
    cours."""
    from concurrent.futures import ThreadPoolExecutor

    cache.mkdir(parents=True, exist_ok=True)
    todo = {y: links for y, links in discover(fetch).items() if not (cache / f"{y}.json").exists()}

    def one(year: int) -> int | None:
        try:
            counts = year_counts(todo[year])
        except (OSError, zipfile.BadZipFile) as err:
            print(f"Recensement {year} : échec, repris au prochain passage ({err})", flush=True)
            return None
        payload = {"year": year, "nomenclature": nomenclature(list(counts)), "counts": counts}
        (cache / f"{year}.json").write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
        print(f"Recensement {year} : {len(counts)} professions", flush=True)
        return year

    with ThreadPoolExecutor(workers) as pool:
        return sorted(y for y in pool.map(one, sorted(todo, reverse=True)) if y)
