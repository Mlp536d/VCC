"""Lance le tableau de bord local : python -m vcc.tableau [--port 8000] [--sans-navigateur]."""

from __future__ import annotations

import argparse
import logging
import threading
import webbrowser
from datetime import datetime, timezone
from pathlib import Path

from vcc.config import load_config
from vcc.http import nouveau_client
from vcc.tableau.collecte import collecter
from vcc.tableau.serveur import Cache, creer_serveur

STATIC = Path(__file__).parent / "static"


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s : %(message)s")
    p = argparse.ArgumentParser(prog="vcc.tableau")
    p.add_argument("--config", default="config/vcc.toml")
    p.add_argument("--port", type=int)
    p.add_argument("--sans-navigateur", action="store_true")
    args = p.parse_args(argv)
    cfg = load_config(Path(args.config))
    client = nouveau_client()
    cache = Cache(lambda: collecter(client, cfg, datetime.now(timezone.utc)), ttl_s=cfg.tableau.rafraichir_min * 60)
    port = args.port or cfg.tableau.port
    serveur = creer_serveur(STATIC, cache, port)
    threading.Thread(target=cache.lire, daemon=True).start()  # première collecte tout de suite
    url = f"http://127.0.0.1:{port}/"
    print(f"Vigie Crue Coulommiers : {url}  (Ctrl+C pour arrêter)")
    if not args.sans_navigateur:
        webbrowser.open(url)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        print("Arrêt.")
    finally:
        serveur.server_close()
        client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
