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


URL_STATION = "https://www.vigicrues.gouv.fr/services/station.json/"


def _nombre(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def parse_bulletin(data) -> datetime | None:
    """Date du bulletin de vigilance (DtHrInfoVigiCru), ou None."""
    try:
        d = datetime.fromisoformat(str(data["DtHrInfoVigiCru"]))
        return d.astimezone(timezone.utc) if d.tzinfo else None
    except (KeyError, TypeError, ValueError):
        return None


def parse_crues(data) -> list[list]:
    """Crues de référence d'une station : [[libellé, hauteur m, débit m3/s], ...]."""
    try:
        crues = data["VigilanceCrues"]["CruesHistoriques"]
    except (KeyError, TypeError):
        return []
    sortie = []
    for c in crues if isinstance(crues, list) else []:
        if isinstance(c, dict) and isinstance(c.get("LbUsuel"), str) and _nombre(c.get("ValHauteur")):
            q = c.get("ValDebit")
            sortie.append([c["LbUsuel"][:60], float(c["ValHauteur"]), q if _nombre(q) else None])
    return sortie


def parse_serie_previsions(data, maintenant: datetime) -> list[list]:
    """Points de prévision à venir : [[date ISO UTC, basse, centrale, haute], ...] en m."""
    prevs = data.get("Simul", {}).get("Prevs") if isinstance(data, dict) and isinstance(data.get("Simul"), dict) else None
    sortie = []
    for p in prevs if isinstance(prevs, list) else []:
        try:
            d = datetime.fromisoformat(str(p["DtPrev"]))
            vals = [p["ResMinPrev"], p["ResMoyPrev"], p["ResMaxPrev"]]
        except (KeyError, TypeError, ValueError):
            continue
        if d.tzinfo and d >= maintenant and all(_nombre(v) and HAUTEUR_MIN_M <= v <= HAUTEUR_MAX_M for v in vals):
            sortie.append([d.astimezone(timezone.utc).isoformat()] + [float(v) for v in vals])
    return sortie


def lire_vigilance_detail(client: httpx.Client, cfg: Config) -> tuple[Couleur | None, datetime | None]:
    data = get_json(client, URL_VIGILANCE)
    return parse_couleur(data, cfg.vigicrues.troncon_code), parse_bulletin(data)


def lire_crues(client: httpx.Client, code_station: str) -> list[list]:
    return parse_crues(get_json(client, URL_STATION, {"CdStationHydro": code_station}))


def lire_serie_previsions(client: httpx.Client, cfg: Config, maintenant: datetime) -> list[list]:
    params = {"CdStationHydro": cfg.stations.reference, "FormatDate": "iso"}
    return parse_serie_previsions(get_json(client, URL_PREVISIONS, params), maintenant)


def lire_vigilance(client: httpx.Client, cfg: Config) -> Couleur | None:
    return parse_couleur(get_json(client, URL_VIGILANCE), cfg.vigicrues.troncon_code)


def lire_prevision(client: httpx.Client, cfg: Config, maintenant: datetime) -> Prevision | None:
    params = {"CdStationHydro": cfg.stations.reference, "FormatDate": "iso"}
    return parse_prevision(get_json(client, URL_PREVISIONS, params), maintenant)
