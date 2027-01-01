"""Chargement de la configuration VCC (config/vcc.toml). Aucun secret ici."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Stations:
    reference: str
    secours: str
    amont: str


@dataclass(frozen=True)
class Vigicrues:
    troncon_libelle: str
    troncon_code: str


@dataclass(frozen=True)
class Seuils:
    montee_declenche_cm_h: float
    montee_fenetre_declenche_h: float
    montee_mesures_min: int
    montee_eteint_cm_h: float
    montee_fenetre_eteint_h: float
    fin_alerte_vert_depuis_h: float
    donnee_trop_ancienne_min: int
    saut_capteur_max_cm: float


@dataclass(frozen=True)
class Envoi:
    intervalle_rappel_h: float
    fuseau: str
    silence_nuit: str
    ecart_min_messages_min: int


@dataclass(frozen=True)
class Tableau:
    aubetin: str
    latitude: float
    longitude: float
    port: int
    rafraichir_min: int


@dataclass(frozen=True)
class Config:
    stations: Stations
    vigicrues: Vigicrues
    seuils: Seuils
    envoi: Envoi
    tableau: Tableau


def _section(data: dict, nom: str, classe: type):
    if nom not in data or not isinstance(data[nom], dict):
        raise ValueError(f"section [{nom}] absente de la configuration")
    valeurs = data[nom]
    champs = classe.__dataclass_fields__
    manquants = [c for c in champs if c not in valeurs]
    if manquants:
        raise ValueError(f"[{nom}] : clés manquantes {manquants}")
    return classe(**{c: valeurs[c] for c in champs})


def load_config(path: Path) -> Config:
    with open(path, "rb") as f:
        data = tomllib.load(f)
    return Config(
        stations=_section(data, "stations", Stations),
        vigicrues=_section(data, "vigicrues", Vigicrues),
        seuils=_section(data, "seuils", Seuils),
        envoi=_section(data, "envoi", Envoi),
        tableau=_section(data, "tableau", Tableau),
    )
