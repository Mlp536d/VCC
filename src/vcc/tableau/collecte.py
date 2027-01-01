"""Rassemble toutes les données du tableau de bord en un seul JSON (chaque source en panne est signalée, pas bloquante)."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

import httpx

from vcc.analyse import mesures_valides, montee_active
from vcc.config import Config
from vcc.decision import niveau_courant
from vcc.modeles import Mesure
from vcc.sources.hubeau import lire_serie
from vcc.sources.meteo import lire_meteo
from vcc.sources.vigicrues import lire_crues, lire_serie_previsions, lire_vigilance_detail

log = logging.getLogger(__name__)


def _horaire(mesures: list[Mesure]) -> list[list]:
    vus, sortie = set(), []
    for m in mesures:
        cle = m.date_utc.strftime("%Y-%m-%dT%H")
        if cle not in vus:
            vus.add(cle)
            sortie.append([m.date_utc.isoformat(), round(m.hauteur_m, 3)])
    return sortie


def _il_y_a_24h(mesures: list[Mesure]) -> float | None:
    if not mesures:
        return None
    cible = mesures[-1].date_utc - timedelta(hours=24)
    proche = min(mesures, key=lambda m: abs(m.date_utc - cible))
    return proche.hauteur_m if abs(proche.date_utc - cible) <= timedelta(hours=1) else None


def collecter(client: httpx.Client, cfg: Config, maintenant: datetime) -> dict:
    erreurs: list[str] = []

    def essayer(f, defaut, nom):
        if nom in erreurs and nom in ("Vigicrues", "Météo"):
            return defaut  # déjà en panne pendant cette collecte : inutile de réessayer
        try:
            return f()
        except Exception as e:  # une source en panne ne bloque pas le tableau
            log.warning("%s indisponible (%s)", nom, type(e).__name__)
            if nom not in erreurs:
                erreurs.append(nom)
            return defaut

    st = cfg.stations
    definitions = [("Meilleray", "amont", [st.amont]), ("Pommeuse", "aval", [st.reference, st.secours]),
                   ("Aubetin", "affluent", [cfg.tableau.aubetin])]
    stations, series = [], {}
    for nom, role, codes in definitions:
        h: list[Mesure] = []
        code = codes[0]
        for code in codes:
            h = essayer(lambda: lire_serie(client, code, "H", maintenant), [], "Hub'Eau")
            if h:
                break
        q = essayer(lambda: lire_serie(client, code, "Q", maintenant, jours=1), [], "Hub'Eau")
        valides = mesures_valides(h, h[-1].date_utc, cfg) if h else []  # sans limite d'âge : pour l'affichage
        ancienne = bool(valides) and maintenant - valides[-1].date_utc > timedelta(minutes=cfg.seuils.donnee_trop_ancienne_min)
        series[nom] = h
        stations.append({
            "code": code, "nom": nom, "role": role, "serie": _horaire(h),
            "dernier": [valides[-1].date_utc.isoformat(), valides[-1].hauteur_m] if valides else None,
            "ancienne": ancienne,
            "h24": _il_y_a_24h(h), "debit": q[-1].hauteur_m if q else None,
            "crues": essayer(lambda: lire_crues(client, codes[0]), [], "Vigicrues"),
        })

    couleur, bulletin = essayer(lambda: lire_vigilance_detail(client, cfg), (None, None), "Vigicrues")
    previsions = essayer(lambda: lire_serie_previsions(client, cfg, maintenant), [], "Vigicrues")
    meteo = essayer(lambda: lire_meteo(client, cfg, maintenant), None, "Météo")
    if meteo is None and "Météo" not in erreurs:
        erreurs.append("Météo")
    montee = montee_active(series["Meilleray"], False, maintenant, cfg)
    return {
        "genere_utc": maintenant.isoformat(),
        "vigilance": {"couleur": couleur.name if couleur else None, "bulletin_utc": bulletin.isoformat() if bulletin else None},
        "montee": montee,
        "niveau": niveau_courant(couleur, montee).name,
        "stations": stations,
        "previsions": previsions,
        "meteo": meteo,
        "erreurs": erreurs,
    }
