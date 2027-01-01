"""Vigilance du tronçon et prévisions Vigicrues (joignables seulement depuis la France)."""

from __future__ import annotations

from datetime import datetime, timezone

import httpx

from vcc.config import Config
from vcc.http import get_json
from vcc.modeles import Couleur, Prevision

URL_VIGILANCE = "https://www.vigicrues.gouv.fr/services/1/InfoVigiCru.geojson"
URL_PREVISIONS = "https://www.vigicrues.gouv.fr/services/previsions.json/"


def parse_couleur(data, troncon_code: str) -> Couleur | None:
    """Couleur du tronçon (champ NivInfViCr : 1 vert à 4 rouge), ou None."""
    if not isinstance(data, dict) or not isinstance(data.get("features"), list):
        return None
    for f in data["features"]:
        props = f.get("properties") if isinstance(f, dict) else None
        if isinstance(props, dict) and props.get("CdEntCru") == troncon_code:
            niv = props.get("NivInfViCr")
            if type(niv) is int and 1 <= niv <= 4:
                return Couleur(niv)
            return None
    return None


def parse_prevision(data) -> Prevision | None:
    """Pic de la tendance centrale (ResMoyPrev, en m) et son heure, ou None."""
    prevs = data.get("Simul", {}).get("Prevs") if isinstance(data, dict) else None
    if not isinstance(prevs, list):
        return None
    meilleure = None
    for p in prevs:
        try:
            h = p["ResMoyPrev"]
            if not isinstance(h, (int, float)) or isinstance(h, bool):
                continue
            d = datetime.fromisoformat(str(p["DtPrev"]))
            if d.tzinfo is None:
                continue
        except (KeyError, ValueError, TypeError):
            continue
        if meilleure is None or h > meilleure.hauteur_m:
            meilleure = Prevision(float(h), d.astimezone(timezone.utc))
    return meilleure


def lire_vigilance(client: httpx.Client, cfg: Config) -> Couleur | None:
    return parse_couleur(get_json(client, URL_VIGILANCE), cfg.vigicrues.troncon_code)


def lire_prevision(client: httpx.Client, cfg: Config) -> Prevision | None:
    params = {"CdStationHydro": cfg.stations.reference, "FormatDate": "iso"}
    return parse_prevision(get_json(client, URL_PREVISIONS, params))
