"""Pluie et humidité des sols à Coulommiers via Open-Meteo (gratuit, sans clé, usage non commercial)."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import httpx

from vcc.config import Config
from vcc.http import get_json

URL = "https://api.open-meteo.com/v1/forecast"
PARIS = ZoneInfo("Europe/Paris")


def _nombre(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def parse_meteo(data, maintenant: datetime) -> dict | None:
    """{pluie: [[date, mm, prévision?]], sol_actuel, sol_7j} ou None si la réponse est inutilisable."""
    try:
        jours, mm = data["daily"]["time"], data["daily"]["precipitation_sum"]
        heures, sol = data["hourly"]["time"], data["hourly"]["soil_moisture_0_to_7cm"]
    except (KeyError, TypeError):
        return None
    auj = maintenant.astimezone(PARIS).date().isoformat()
    pluie = [[str(j), float(v), str(j) > auj] for j, v in zip(jours, mm) if _nombre(v) and 0 <= v <= 500]
    heure = maintenant.astimezone(PARIS).strftime("%Y-%m-%dT%H:00")
    valeurs = [(str(h), v) for h, v in zip(heures, sol) if _nombre(v) and 0 <= v <= 1]
    actuel = next((v for h, v in valeurs if h == heure), None)
    return {"pluie": pluie, "sol_actuel": actuel, "sol_7j": valeurs[0][1] if valeurs else None}


def lire_meteo(client: httpx.Client, cfg: Config, maintenant: datetime) -> dict | None:
    t = cfg.tableau
    params = {
        "latitude": t.latitude, "longitude": t.longitude, "daily": "precipitation_sum",
        "hourly": "soil_moisture_0_to_7cm", "past_days": 7, "forecast_days": 4, "timezone": "Europe/Paris",
    }
    return parse_meteo(get_json(client, URL, params), maintenant)
