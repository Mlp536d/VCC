"""Petit serveur web local (127.0.0.1 seulement) : la page et /api/donnees."""

from __future__ import annotations

import json
import logging
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

log = logging.getLogger(__name__)


class Cache:
    """Garde les données ttl_s secondes ; en cas d'échec, garde les dernières bonnes."""

    def __init__(self, fournisseur: Callable[[], dict], ttl_s: float, horloge: Callable[[], float] = time.monotonic):
        self.fournisseur, self.ttl_s, self.horloge = fournisseur, ttl_s, horloge
        self._valeur, self._quand, self._verrou = None, None, threading.Lock()

    def lire(self) -> dict | None:
        with self._verrou:
            if self._quand is None or self.horloge() - self._quand >= self.ttl_s:
                try:
                    self._valeur = self.fournisseur()
                    self._quand = self.horloge()
                except Exception:
                    log.exception("collecte impossible")
            return self._valeur


def creer_serveur(dossier_static: Path, cache: Cache, port: int) -> ThreadingHTTPServer:
    page = (Path(dossier_static) / "index.html").read_bytes

    class Gestionnaire(BaseHTTPRequestHandler):
        def _envoyer(self, code: int, corps: bytes, type_: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", type_)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            try:
                self.wfile.write(corps)
            except ConnectionError:
                log.debug("le navigateur a fermé la connexion avant la réponse")

        def do_GET(self):  # noqa: N802
            chemin = self.path.split("?", 1)[0]
            if chemin in ("/", "/index.html"):
                self._envoyer(200, page(), "text/html; charset=utf-8")
            elif chemin == "/api/donnees":
                d = cache.lire()
                if d is None:
                    self._envoyer(503, b'{"erreur":"donnees indisponibles"}', "application/json")
                else:
                    self._envoyer(200, json.dumps(d, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")
            else:
                self._envoyer(404, b"introuvable", "text/plain; charset=utf-8")

        def log_message(self, fmt, *args):
            log.debug(fmt, *args)

    return ThreadingHTTPServer(("127.0.0.1", port), Gestionnaire)
