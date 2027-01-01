"""Client HTTP commun : HTTPS seulement, timeout 10 s, 3 essais."""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Callable

import httpx

log = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

ESSAIS = 3
ATTENTES_S = (2, 4)
attendre = time.sleep  # remplaçable dans les tests
_COMMENTAIRE = re.compile(r"^\s*<!--.*?-->\s*", re.S)


class SourceIndisponible(Exception):
    """Une source n'a pas répondu correctement après tous les essais."""


def nouveau_client() -> httpx.Client:
    return httpx.Client(timeout=10, headers={"User-Agent": "VCC (github.com/Mlp536d/VCC)"})


def exiger_https(url: str) -> None:
    if not url.startswith("https://"):
        raise ValueError("seules les adresses https:// sont autorisées")


def get_json(
    client: httpx.Client,
    url: str,
    params: dict | None = None,
    sleep: Callable[[float], None] | None = None,
) -> dict | list:
    sleep = sleep or attendre
    exiger_https(url)
    hote, cause = httpx.URL(url).host, "inconnue"
    for essai in range(ESSAIS):
        try:
            r = _get_https(client, url, params)
            if r.status_code in (200, 206):
                return json.loads(_COMMENTAIRE.sub("", r.text, count=1))
            cause = f"HTTP {r.status_code}"
        except _RedirectionRefusee:
            cause = "redirection hors https refusée"
            break
        except httpx.HTTPError as e:
            cause = type(e).__name__
        except ValueError:
            cause = "réponse non JSON"
        if essai < ESSAIS - 1:
            sleep(ATTENTES_S[essai])
    log.warning("%s injoignable (%s)", hote, cause)
    raise SourceIndisponible(hote)


class _RedirectionRefusee(Exception):
    pass


def _get_https(client: httpx.Client, url: str, params: dict | None) -> httpx.Response:
    """GET qui suit jusqu'à 5 redirections, seulement vers du https."""
    r = client.get(url, params=params)
    for _ in range(5):
        if not r.is_redirect or r.next_request is None:
            return r
        suivante = r.next_request.url
        if suivante.scheme != "https":
            raise _RedirectionRefusee()
        r = client.get(suivante)
    return r
