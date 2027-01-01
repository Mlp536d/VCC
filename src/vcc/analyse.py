"""Validation des mesures, tendance et avis de montée."""

from __future__ import annotations

from datetime import datetime, timedelta

from vcc.config import Config
from vcc.modeles import Mesure

QUINZE_MIN = timedelta(minutes=15)


def mesures_valides(mesures: list[Mesure], maintenant: datetime, cfg: Config) -> list[Mesure]:
    """Série triée, sans sauts de capteur ; vide si la mesure la plus récente est trop ancienne."""
    serie = sorted((m for m in mesures if m.date_utc <= maintenant), key=lambda m: m.date_utc)
    if not serie or maintenant - serie[-1].date_utc > timedelta(minutes=cfg.seuils.donnee_trop_ancienne_min):
        return []
    saut_max_m = cfg.seuils.saut_capteur_max_cm / 100
    gardees = [serie[0]]
    for m in serie[1:]:
        ref = gardees[-1]
        if m.date_utc - ref.date_utc <= QUINZE_MIN and abs(m.hauteur_m - ref.hauteur_m) > saut_max_m:
            continue
        gardees.append(m)
    return gardees


def tendance_cm_h(mesures: list[Mesure], fenetre_h: float, mesures_min: int, maintenant: datetime) -> float | None:
    """Pente par moindres carrés (cm/h) sur la fenêtre, ou None si trop peu de mesures."""
    debut = maintenant - timedelta(hours=fenetre_h)
    points = [((m.date_utc - debut).total_seconds() / 3600, m.hauteur_m * 100) for m in mesures if debut <= m.date_utc <= maintenant]
    if len(points) < max(mesures_min, 2):
        return None
    n = len(points)
    mx = sum(x for x, _ in points) / n
    my = sum(y for _, y in points) / n
    den = sum((x - mx) ** 2 for x, _ in points)
    if den == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in points) / den


def montee_active(mesures_amont: list[Mesure], etait_active: bool, maintenant: datetime, cfg: Config) -> bool:
    s = cfg.seuils
    valides = mesures_valides(mesures_amont, maintenant, cfg)
    if etait_active:
        t = tendance_cm_h(valides, s.montee_fenetre_eteint_h, s.montee_mesures_min, maintenant)
        return t is not None and t >= s.montee_eteint_cm_h
    t = tendance_cm_h(valides, s.montee_fenetre_declenche_h, s.montee_mesures_min, maintenant)
    return t is not None and t >= s.montee_declenche_cm_h
