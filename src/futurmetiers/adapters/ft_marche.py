"""France Travail, API « Marché du travail » (stats-offres-demandes-emploi v1) : chiffres France
entière par code ROME 4.0, trimestre par trimestre depuis 2021. Offres : TOFF-CUMUL12MOIS (toutes
offres, partenaires compris, cumul 12 mois). Demandeurs d'emploi : ABC (fin de trimestre).
Identifiants gratuits sur francetravail.io (FT_CLIENT_ID, FT_CLIENT_SECRET)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

# --- Historique trimestriel par l'API (identifiants francetravail.io requis) ---------------
API = "https://api.francetravail.io/partenaire/stats-offres-demandes-emploi/v1"
SCOPE = "api_stats-offres-demandes-emploiv1 offresetdemandesemploi"
QUERIES = {  # chemin, nomenclature demandée, séries gardées
    "offers": ("indicateur/stat-offres", "ORIGINEOFF", ("TOFF", "TOFF-CUMUL12MOIS")),
    "seekers": ("indicateur/stat-demandeurs", "CATCAND", ("ABC",)),
}


def series_from_response(resp: dict[str, Any], keep: tuple[str, ...]) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {k: {} for k in keep}
    for row in resp.get("listeValeursParPeriode", []):
        if row.get("codeNomenclature") in out:
            out[row["codeNomenclature"]][row["codePeriode"]] = round(row["valeurPrincipaleNombre"])
    return out


def fetch_history(
    codes: list[str], client_id: str, secret: str, out: Path, workers: int = 6
) -> dict[str, Any]:
    """France entière, toutes périodes disponibles, pour chaque code ROME. Reprend là où un
    fichier `out` existant s'est arrêté (le réseau coupe parfois). Quelques appels en parallèle,
    sous le quota de l'API (10 par seconde)."""
    import gzip
    import json
    import threading
    import time
    import urllib.error
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor, as_completed

    from futurmetiers.adapters.france_travail import TOKEN_URL, post_token

    data: dict[str, Any] = (
        json.loads(out.read_text(encoding="utf-8")) if out.exists() else {"codes": {}}
    )
    lock = threading.Lock()
    tok: dict[str, Any] = {
        "value": post_token(TOKEN_URL, client_id, secret, SCOPE),
        "born": time.time(),
    }

    def token() -> str:
        with lock:
            if time.time() - tok["born"] > 1200:
                tok["value"] = post_token(TOKEN_URL, client_id, secret, SCOPE)
                tok["born"] = time.time()
            return str(tok["value"])

    def one(code: str) -> tuple[str, dict[str, Any], str | None]:
        entry: dict[str, Any] = {}
        dat = None
        for name, (path, nomenclature, keep) in QUERIES.items():
            body = json.dumps(
                {
                    "codeTypeTerritoire": "NAT",
                    "codeTerritoire": "FR",
                    "codeTypeActivite": "ROME",
                    "codeActivite": code,
                    "codeTypePeriode": "TRIMESTRE",
                    "codeTypeNomenclature": nomenclature,
                }
            ).encode()
            for attempt in range(4):
                req = urllib.request.Request(
                    f"{API}/{path}",
                    data=body,
                    method="POST",
                    headers={
                        "Authorization": f"Bearer {token()}",
                        "Accept": "application/json",
                        "Content-Type": "application/json",
                        "Accept-Encoding": "gzip",  # réponses de 1,5 Mo, 8 fois moins compressées
                    },
                )
                try:
                    with urllib.request.urlopen(req, timeout=40) as r:
                        raw = r.read()
                        if r.headers.get("Content-Encoding") == "gzip":
                            raw = gzip.decompress(raw)
                        resp = json.loads(raw)
                        dat = dat or resp.get("datMaj")
                        entry[name] = series_from_response(resp, keep)
                    break
                except urllib.error.HTTPError as err:
                    # 204/404 : code inconnu ; 500 « pas pu trouver la liste » : aucune donnée
                    if err.code in (204, 404) or b"trouver la liste" in err.read():
                        entry[name] = series_from_response({}, keep)
                        break
                    time.sleep(2 * (attempt + 1))
                except (urllib.error.URLError, TimeoutError, ConnectionError):
                    time.sleep(2 * (attempt + 1))
        return code, entry, dat

    todo = [c for c in codes if c not in data["codes"]]
    with ThreadPoolExecutor(workers) as pool:
        for i, fut in enumerate(as_completed(pool.submit(one, c) for c in todo)):
            code, entry, dat = fut.result()
            if len(entry) == len(QUERIES):  # incomplet : sera repris au prochain lancement
                data["codes"][code] = entry
            data.setdefault("datMaj", dat)
            if i % 50 == 0:
                out.write_text(json.dumps(data), encoding="utf-8")
                print(f"{i}/{len(todo)}", flush=True)
    out.write_text(json.dumps(data), encoding="utf-8")
    return data


def needs_refresh(stored: str | None, latest: str) -> bool:
    return stored != latest


def latest_release(client_id: str, secret: str) -> str:
    """Date de mise à jour du producteur, lue sur un seul appel léger (dernière période)."""
    import gzip
    import json
    import urllib.request

    from futurmetiers.adapters.france_travail import TOKEN_URL, post_token

    token = post_token(TOKEN_URL, client_id, secret, SCOPE)
    body = json.dumps(
        {
            "codeTypeTerritoire": "NAT",
            "codeTerritoire": "FR",
            "codeTypeActivite": "ROME",
            "codeActivite": "M1811",
            "codeTypePeriode": "TRIMESTRE",
            "codeTypeNomenclature": "CATCAND",
            "dernierePeriode": True,
        }
    ).encode()
    req = urllib.request.Request(
        f"{API}/indicateur/stat-demandeurs",
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
    return str(json.loads(raw)["datMaj"])
