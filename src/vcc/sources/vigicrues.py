"""Vigilance du tronçon et prévisions Vigicrues (joignables seulement depuis la France)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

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


HAUTEUR_MIN_M, HAUTEUR_MAX_M = -1.0, 10.0
PREVISION_PERIMEE = timedelta(hours=24)


def parse_prevision(data, maintenant: datetime) -> Prevision | None:
    """Pic à venir de la tendance centrale (ResMoyPrev, en m), ou None.

    Ignore les points passés, les valeurs hors plage et une simulation de plus de 24 h.
    """
    simul = data.get("Simul", {}) if isinstance(data, dict) else {}
    prevs = simul.get("Prevs") if isinstance(simul, dict) else None
    if not isinstance(prevs, list):
        return None
    try:
        prod = datetime.fromisoformat(str(simul.get("DtProdSimul")))
        if prod.tzinfo and maintenant - prod > PREVISION_PERIMEE:
            return None
    except ValueError:
        pass
    points = []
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
        if d >= maintenant and HAUTEUR_MIN_M <= h <= HAUTEUR_MAX_M:
            points.append((d.astimezone(timezone.utc), float(h)))
    if not points:
        return None
    points.sort()
    date, h = max(points, key=lambda x: x[1])
    return Prevision(h, date, fin_horizon=date == points[-1][0])


def lire_vigilance(client: httpx.Client, cfg: Config) -> Couleur | None:
    return parse_couleur(get_json(client, URL_VIGILANCE), cfg.vigicrues.troncon_code)


def lire_prevision(client: httpx.Client, cfg: Config, maintenant: datetime) -> Prevision | None:
    params = {"CdStationHydro": cfg.stations.reference, "FormatDate": "iso"}
    return parse_prevision(get_json(client, URL_PREVISIONS, params), maintenant)
