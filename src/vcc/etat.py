"""État persistant entre deux exécutions (etat/etat.json sur la branche etat)."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, fields
from datetime import datetime
from pathlib import Path

from vcc.modeles import Couleur, Niveau

log = logging.getLogger(__name__)

_DATES = ("dernier_envoi_utc", "vert_depuis_utc", "derniere_vigicrues_ok_utc", "derniere_donnee_ok_utc", "vigicrues_ko_depuis_utc")


@dataclass
class Etat:
    niveau_annonce: Niveau = Niveau.VERT
    derniere_couleur: Couleur | None = None
    montee_active: bool = False
    dernier_envoi_utc: datetime | None = None
    vert_depuis_utc: datetime | None = None
    derniere_vigicrues_ok_utc: datetime | None = None
    derniere_donnee_ok_utc: datetime | None = None
    indispo_signalee: bool = False
    vigicrues_ko_depuis_utc: datetime | None = None
    vigicrues_indispo_signalee: bool = False
    echecs_envoi: int = 0


def _vers_json(etat: Etat) -> dict:
    d = asdict(etat)
    d["niveau_annonce"] = etat.niveau_annonce.name
    d["derniere_couleur"] = etat.derniere_couleur.name if etat.derniere_couleur else None
    for k in _DATES:
        d[k] = d[k].isoformat() if d[k] else None
    return d


def _depuis_json(d: dict) -> Etat:
    connus = {f.name for f in fields(Etat)}
    d = {k: v for k, v in d.items() if k in connus}
    if "niveau_annonce" in d:
        d["niveau_annonce"] = Niveau[d["niveau_annonce"]]
    if d.get("derniere_couleur"):
        d["derniere_couleur"] = Couleur[d["derniere_couleur"]]
    for k in _DATES:
        if d.get(k):
            d[k] = datetime.fromisoformat(d[k])
    return Etat(**d)


def charger(path: Path) -> Etat:
    if not path.exists():
        return Etat()
    try:
        return _depuis_json(json.loads(path.read_text(encoding="utf-8")))
    except (ValueError, KeyError, TypeError):
        log.warning("état illisible, repart de l'état initial")
        return Etat()


def sauver(etat: Etat, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_vers_json(etat), indent=2) + "\n", encoding="utf-8")
