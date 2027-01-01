"""Client HTTP commun : HTTPS seulement, timeout 10 s, 3 essais."""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Callable

import httpx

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
    for essai in range(ESSAIS):
        try:
            r = client.get(url, params=params)
            if r.status_code in (200, 206):
                return json.loads(_COMMENTAIRE.sub("", r.text, count=1))
        except (httpx.HTTPError, ValueError):
            pass
        if essai < ESSAIS - 1:
            sleep(ATTENTES_S[essai])
    raise SourceIndisponible(httpx.URL(url).host)
