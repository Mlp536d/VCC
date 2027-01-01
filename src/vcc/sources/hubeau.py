"""Lecture des hauteurs d'eau temps réel via Hub'Eau Hydrométrie v2."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx

from vcc.http import get_json
from vcc.modeles import Mesure

URL = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/observations_tr"
PROFONDEUR_H = 4


def parse_hubeau(data: dict) -> list[Mesure]:
    """Convertit la réponse Hub'Eau en mesures (hauteurs mm vers m, ici seulement)."""
    mesures = []
    for obs in data.get("data", []) if isinstance(data, dict) else []:
        try:
            valeur = obs["resultat_obs"]
            if not isinstance(valeur, (int, float)) or isinstance(valeur, bool):
                continue
            date = datetime.fromisoformat(str(obs["date_obs"]).replace("Z", "+00:00"))
            if date.tzinfo is None:
                continue
            mesures.append(Mesure(str(obs["code_station"]), date.astimezone(timezone.utc), valeur / 1000))
        except (KeyError, ValueError, TypeError):
            continue
    return sorted(mesures, key=lambda m: m.date_utc)


def lire_serie(client: httpx.Client, code_station: str, grandeur: str, maintenant: datetime, jours: int = 7) -> list[Mesure]:
    """Série brute (pas de 5 à 10 min) sur plusieurs jours ; H en m, Q en m3/s."""
    params = {
        "code_entite": code_station,
        "grandeur_hydro": grandeur,
        "date_debut_obs": (maintenant - timedelta(days=jours)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "size": 5000,
        "sort": "desc",
        "fields": "code_station,date_obs,resultat_obs",
    }
    return parse_hubeau(get_json(client, URL, params))


def lire_hauteurs(client: httpx.Client, code_station: str, maintenant: datetime | None = None) -> list[Mesure]:
    maintenant = maintenant or datetime.now(timezone.utc)
    params = {
        "code_entite": code_station,
        "grandeur_hydro": "H",
        "date_debut_obs": (maintenant - timedelta(hours=PROFONDEUR_H)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "size": 200,
        "sort": "desc",
        "fields": "code_station,date_obs,resultat_obs",
    }
    return parse_hubeau(get_json(client, URL, params))
