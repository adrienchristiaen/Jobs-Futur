"""Registre des sources et mise à jour automatique des données brutes.

Chaque source dit où la trouver. Les sources de l'Insee sont *découvertes* : on cherche la
dernière édition publiée (nouvelle année du recensement, de l'enquête Emploi, des salaires),
si bien que le site passe seul au millésime suivant. Les fichiers de la Dares, que son site
refuse aux robots, sont gardés dans data/cache (licence ouverte) et resservent tels quels.

Rien n'est jamais effacé : si un téléchargement échoue, l'ancienne version est conservée.
"""

from __future__ import annotations

import hashlib
import http.client
import io
import json
import re
import shutil
import time
import urllib.request
import zipfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

INSEE = "https://www.insee.fr"
USER_AGENT = "Mozilla/5.0 (compatible; futurs-des-metiers/1.0; open data refresh)"


def http_get(url: str, data: bytes | None = None, timeout: int = 600, tries: int = 4) -> bytes:
    """GET (ou POST si `data`), avec quelques nouvelles tentatives espacées."""
    headers = {"User-Agent": USER_AGENT}
    if data is not None:
        headers["Content-Type"] = "application/json"
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return bytes(response.read())
        except (OSError, http.client.HTTPException):
            if attempt == tries - 1:
                raise
            time.sleep(5 * 2**attempt)
    raise AssertionError("inatteignable")


Fetch = Callable[..., bytes]

# ---- découverte des éditions de l'Insee ----


def latest_editions(documents: Iterable[dict[str, object]], title: str) -> list[tuple[int, int]]:
    """(année, identifiant) des fichiers détail dont le titre suit le motif `title` (avec
    l'année en groupe), du plus récent au plus ancien."""
    out = []
    pattern = re.compile(title)
    for d in documents:
        m = pattern.fullmatch(str(d.get("titre", "")).strip())
        if m and "ichier" in str(d.get("sousTitre") or ""):
            out.append((int(m.group(1)), int(str(d["id"]))))
    return sorted(set(out), reverse=True)


def file_links(page: str, product: int, pattern: str) -> list[str]:
    links = re.findall(rf"/fr/statistiques/fichier/{product}/[^\"'\s<>]+", page)
    return sorted({INSEE + link for link in links if re.search(pattern, link)})


def insee_search(query: str, fetch: Fetch = http_get) -> list[dict[str, object]]:
    body = json.dumps({"q": query, "start": 0, "rows": 30}).encode()
    found = json.loads(fetch(f"{INSEE}/fr/solr/consultation?q=x", data=body))
    return list(found.get("documents", []))


def insee_files(
    query: str, title: str, pattern: str, fetch: Fetch = http_get, years: int = 1
) -> list[tuple[int, list[str]]]:
    """Liens des fichiers des `years` dernières éditions trouvées."""
    out = []
    for year, product in latest_editions(insee_search(query, fetch), title)[:years]:
        page = fetch(f"{INSEE}/fr/statistiques/{product}").decode("utf-8", "replace")
        links = file_links(page, product, pattern)
        if links:
            out.append((year, links))
    return out


# ---- registre ----


@dataclass(frozen=True)
class Source:
    name: str
    producer: str
    licence: str
    dest: str  # chemin relatif dans data/raw (fichier, ou dossier pour les archives)
    url: str | None = None
    discover: Callable[[Fetch], list[tuple[int, list[str]]]] | None = None
    cached: bool = False  # fichier conservé dans data/cache (site source fermé aux robots)
    unzip: str | None = None  # motif des fichiers à extraire d'une archive
    notes: str = ""
    edition: dict[str, object] = field(default_factory=dict)


def _rp(fetch: Fetch) -> list[tuple[int, list[str]]]:
    return insee_files(
        "Individus localisés à la région fichier détail",
        r"Individus localisés à la région en (\d{4})",
        r"indregz[a-z]\.zip$",
        fetch,
    )


def _eec(fetch: Fetch) -> list[tuple[int, list[str]]]:
    return insee_files(
        "Enquête emploi en continu fichier détail",
        r"Activité, emploi et chômage en (\d{4})",
        r"/FD_csv_[^/]*\.zip$",
        fetch,
        years=5,
    )


def _bts(fetch: Fetch) -> list[tuple[int, list[str]]]:
    return insee_files(
        "Description des emplois salariés fichier détail",
        r"Description des emplois salariés en (\d{4})",
        r"FD_SALAAN_\d{4}\.parquet$",
        fetch,
    )


SOURCES: tuple[Source, ...] = (
    Source("Emploi par famille de métiers 2004-2024", "Dares", "Licence ouverte", "dynamique_emploi_2004_2024.xlsx", cached=True),
    Source("Structure par âge des familles de métiers", "Dares", "Licence ouverte", "structure_age.xlsx", cached=True),
    Source("Séries FAP 2009 (1982-2014)", "Dares", "Licence ouverte", "fap2009_dynamique_emploi.xls", cached=True),
    Source("Table PCS 2020 → FAP 2021", "Dares", "Licence ouverte", "pcs2020_fap2021.xlsx", cached=True),
    Source("Bascule FAP 2009 → FAP 2021", "Dares", "Licence ouverte", "bascule_fap2009_fap2021.xlsx", cached=True),
    Source("Table ROME → FAP 2021", "Dares", "Licence ouverte", "dares_rome_fap2021.csv", cached=True),
    Source("Matrice PCS 2020 → ISCO-08", "Insee", "Licence ouverte", "insee_pcs2020_isco08.csv",
           url=f"{INSEE}/fr/statistiques/fichier/8292892/Matrice_PCS_ISCO_pour_programmes.csv"),
    Source("Matrice PCS 2003 → PCS 2020", "Insee", "Licence ouverte", "insee_pcs2003_pcs2020.csv",
           url=f"{INSEE}/fr/statistiques/fichier/6205275/matrice_P2003_P2020.csv"),
    Source("Recensement, individus localisés à la région", "Insee", "Licence ouverte", "census",
           discover=_rp, unzip=r"FD_.*\.csv$"),
    Source("Enquête Emploi en continu, fichiers détail", "Insee", "Licence ouverte", "eec",
           discover=_eec, unzip=r"(?i)^FD_(csv_)?EEC.*\.csv$"),
    Source("Projections de population 2021-2070 (scénario central)", "Insee", "Licence ouverte", "insee_projections_population_2021_2070.xlsx",
           url=f"{INSEE}/fr/statistiques/fichier/5894083/00_central.xlsx"),
    Source("Base Tous salariés, fichier salariés", "Insee", "Licence ouverte", "bts_salaries.parquet",
           discover=_bts),
    Source("Exposition des professions à l'IA générative (WP 140)", "OIT", "CC BY 4.0", "ilo_wp140.pdf",
           url="https://www.ilo.org/sites/default/files/2025-05/WP140_web.pdf"),
    Source("AIOE, exposition des métiers à l'IA", "Felten, Raj et Seamans", "libre (dépôt public)", "aioe.xlsx",
           url="https://raw.githubusercontent.com/AIOE-Data/AIOE/main/AIOE_DataAppendix.xlsx"),
    Source("GPTs are GPTs, exposition par métier", "Eloundou et al.", "MIT", "gpts.csv",
           url="https://raw.githubusercontent.com/openai/GPTs-are-GPTs/main/data/occ_level.csv"),
    Source("Economic Index, exposition observée", "Anthropic", "CC BY", "anthropic_job_exposure.csv",
           url="https://huggingface.co/datasets/Anthropic/EconomicIndex/resolve/main/labor_market_impacts/job_exposure.csv"),
    Source("Les métiers en 2030 (national)", "France Stratégie et Dares", "Licence ouverte", "metiers2030_national.xlsx",
           url="https://www.strategie-plan.gouv.fr/files/files/Publications/2021%20SP/2022-03-10%20-%20Les%20m%C3%A9tiers%20en%202030/fs-2022-pmq-cahier_de_graphiques-mars_0.xlsx"),
    Source("Les métiers en 2030 (régions)", "France Stratégie et Dares", "Licence ouverte", "metiers2030_regions.xlsx",
           url="https://www.strategie-plan.gouv.fr/files/files/Publications/Excel/metiers_2030_regions_-_donnees_completes.xlsx"),
    Source("Répertoire des métiers ROME 4.0", "France Travail", "Licence ouverte", "rome",
           url="https://api.francetravail.fr/api-nomenclatureemploi/v1/open-data/csv",
           unzip=r"unix_(referentiel_appellation|referentiel_code_rome|rubrique_mobilite)_v\d+_utf8\.csv$"),
    Source("Fiches métiers ROME 4.0 (définitions, compétences)", "France Travail", "Licence ouverte", "rome_full",
           url="https://api.francetravail.fr/api-nomenclatureemploi/v1/open-data/csv",
           unzip=r"unix_(referentiel_code_rome|texte|item|coherence_item)_v\d+_utf8\.csv$"),
    Source("Offres d'emploi en ligne par catégorie", "Indeed Hiring Lab", "CC BY 4.0", "indeed_fr_sector.csv",
           url="https://raw.githubusercontent.com/hiring-lab/job_postings_tracker/master/FR/job_postings_by_sector_FR.csv"),
    Source("Contours des régions", "G. David (france-geojson)", "Licence ouverte", "regions.geojson",
           url="https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/regions-version-simplifiee.geojson"),
)  # fmt: skip


# ---- téléchargement ----


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def _store(source: Source, raw: Path, year: int | None, blobs: list[tuple[str, bytes]]) -> None:
    target = raw / source.dest
    if source.unzip is None:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blobs[0][1])
        return
    sub = target / f"y{year}" if source.dest == "eec" and year else target
    if source.dest != "eec" and target.exists():
        shutil.rmtree(target)  # nouvelle édition complète : on remplace l'ancienne
    sub.mkdir(parents=True, exist_ok=True)
    for _, blob in blobs:
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for name in z.namelist():
                if re.search(source.unzip, Path(name).name):
                    (sub / Path(name).name).write_bytes(z.read(name))


def update_sources(
    raw: Path,
    cache: Path,
    lock_path: Path,
    fetch: Fetch = http_get,
    sources: Iterable[Source] = SOURCES,
) -> list[dict[str, object]]:
    """Met à jour data/raw ; renvoie, pour chaque source, ce qui s'est passé."""
    lock = json.loads(lock_path.read_text(encoding="utf-8")) if lock_path.exists() else {}
    report = []
    now = datetime.now(UTC).strftime("%Y-%m-%d")
    for s in sources:
        previous = lock.get(s.name, {})
        entry: dict[str, object] = {
            "producer": s.producer,
            "licence": s.licence,
            "checked": now,
        }
        try:
            if s.cached:
                blob = (cache / s.dest).read_bytes()
                _store(s, raw, None, [(s.dest, blob)])
                entry |= {
                    "status": "copie conservée",
                    "sha": _sha(blob),
                    "url": None,
                    "edition": None,
                }
            else:
                editions = s.discover(fetch) if s.discover else [(0, [s.url or ""])]
                if not editions:
                    raise ValueError("aucune édition trouvée")
                same_edition = s.discover and previous.get("url") == editions[0][1][0]
                if same_edition and (raw / s.dest).exists():
                    entry |= {k: previous.get(k) for k in ("sha", "url", "edition", "updated")}
                    entry["status"] = "inchangée (même édition)"
                    report.append({"name": s.name, **entry})
                    lock[s.name] = entry
                    continue
                digests: list[str] = []
                for year, urls in editions:
                    blobs = [(u, fetch(u)) for u in urls]
                    digests += [_sha(b) for _, b in blobs]
                    _store(s, raw, year, blobs)
                sha = _sha("".join(digests).encode())
                changed = previous.get("sha") != sha
                entry |= {
                    "status": "mise à jour" if changed else "inchangée",
                    "sha": sha,
                    "url": editions[0][1][0],
                    "edition": editions[0][0] or None,
                    "updated": now if changed else previous.get("updated", now),
                }
        except Exception as exc:  # une source en panne ne bloque pas les autres
            entry |= {k: previous.get(k) for k in ("sha", "url", "edition", "updated")}
            entry["status"] = f"échec, version précédente gardée ({type(exc).__name__})"
        report.append({"name": s.name, **entry})
        lock[s.name] = {k: v for k, v in entry.items() if k != "name"}
    lock_path.write_text(json.dumps(lock, ensure_ascii=False, indent=1), encoding="utf-8")
    return report
