"""Connexion aux API France Travail (jeton OAuth2 « client credentials »)."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

TOKEN_URL = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire"


def post_token(url: str, client_id: str, secret: str, scope: str) -> str:
    body = urllib.parse.urlencode(
        {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": secret,
            "scope": scope,
        }
    ).encode()
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body), timeout=40) as r:
                return str(json.load(r)["access_token"])
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("jeton France Travail impossible à obtenir")
