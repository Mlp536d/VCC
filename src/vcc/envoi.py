"""Envoi WhatsApp via CallMeBot et battement de coeur healthchecks.io. Aucun secret journalisé."""

from __future__ import annotations

import logging
import time
from typing import Callable

import httpx

from vcc.http import ATTENTES_S, ESSAIS, exiger_https

log = logging.getLogger(__name__)
URL_CALLMEBOT = "https://api.callmebot.com/whatsapp.php"


def envoyer_whatsapp(
    client: httpx.Client, telephone: str, cle: str, texte: str, sleep: Callable[[float], None] = time.sleep
) -> bool:
    exiger_https(URL_CALLMEBOT)
    params = {"phone": telephone, "text": texte, "apikey": cle}
    for essai in range(ESSAIS):
        try:
            r = client.get(URL_CALLMEBOT, params=params)
        except (httpx.ConnectError, httpx.ConnectTimeout):
            if essai < ESSAIS - 1:
                sleep(ATTENTES_S[essai])
            continue
        except httpx.HTTPError:
            log.error("envoi WhatsApp : erreur réseau pendant l'envoi")
            return False
        corps = r.text.lower()
        ok = r.status_code == 200 and "error" not in corps and "invalid" not in corps
        if not ok:
            log.error("envoi WhatsApp refusé (HTTP %s)", r.status_code)
        return ok
    log.error("envoi WhatsApp : CallMeBot injoignable")
    return False


def ping(client: httpx.Client, url: str | None, echec: bool) -> None:
    if not url:
        return
    try:
        exiger_https(url)
        client.get(url.rstrip("/") + ("/fail" if echec else ""))
    except (httpx.HTTPError, ValueError):
        log.warning("battement de coeur non envoyé")
